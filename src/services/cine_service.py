from connection.db.mongo_atlas import MongoCrud
from connection.db.env_conect import MONGODB_URI
from models.init import User, Movie, Funcion, Auditorium, Transaction
from utils.enum.metodoPago import MetodoPago
from utils.enum.estadoCmpra import EstadoCompra
from pydantic import ValidationError
from datetime import datetime
from bson import ObjectId
from bson.errors import InvalidId


class CineService:
    def __init__(self, db_name: str = "cine_db"):
        self.user = MongoCrud(MONGODB_URI, db_name, "users")
        self.movie = MongoCrud(MONGODB_URI, db_name, "movies")
        self.function = MongoCrud(MONGODB_URI, db_name, "functions")
        self.transaction = MongoCrud(MONGODB_URI, db_name, "transaction")
        self.auditorium = MongoCrud(MONGODB_URI, db_name, "auditorium")
        self._ensure_indexes()

    def _ensure_indexes(self):
        self.user.createUniqueIndex(["documento"])
        self.movie.createUniqueIndex(["nombre"])
        self.auditorium.createUniqueIndex(["nombre"])
        self.function.createUniqueIndex(["auditorium_id", "horario"])

    #CREACIÓN
    def user_creation(self, user_data: dict) -> bool:
        return self._creation(self.user, User, user_data, ["documento"], "Usuario")

    def movie_creation(self, movie_data: dict) -> bool:
        return self._creation(self.movie, Movie, movie_data, ["nombre"], "Pelicula")

    def auditorium_creation(self, auditorium_data: dict) -> bool:
        return self._creation(self.auditorium, Auditorium, auditorium_data, ["nombre"], "Auditorio")

    def function_creation(self, function_data: dict) -> bool:
        """Espera: pelicula_id, auditorium_id, horario, precio.
        Los asientos se generan aquí a partir del auditorio (se guardan como una 'foto':
        si luego editas el auditorio, las funciones ya vendidas no cambian)."""
        pelicula = self._find_by_id(self.movie, function_data.get("pelicula_id"))
        sala = self._find_by_id(self.auditorium, function_data.get("auditorium_id"))
        if pelicula is None or sala is None:
            print("Error: la película o el auditorio no existen.")
            return False
        asientos = self._generar_asientos(sala["fila"], sala["columna"])
        data = {
            **function_data,
            "asientos_ocupados": [],
            "asientos_disponibles": asientos,
            "capacidad": len(asientos),
        }
        return self._creation(self.function, Funcion, data, ["auditorium_id", "horario"], "Funcion")

    def _creation(self, crud: MongoCrud, model_class, data: dict,
                  unique_fields: list[str], entity_name: str) -> bool:
        try:
            validado = model_class(**data)
        except ValidationError as e:
            print(f"Los datos del {entity_name} no son validos: {e}")
            return False
        # El filtro se arma con los datos YA validados (p. ej. horario ya es datetime)
        filtro = {campo: getattr(validado, campo) for campo in unique_fields}
        if crud.findOne(filtro) is not None:
            print(f"Error: {entity_name} ya existe dentro de la base de datos")
            return False
        return crud.insertOne(validado.model_dump())

    @staticmethod
    def _generar_asientos(filas: int, columnas: int) -> list[str]:
        # 2 filas x 3 columnas -> ["A1","A2","A3","B1","B2","B3"]
        return [f"{chr(65 + f)}{c}" for f in range(filas) for c in range(1, columnas + 1)]

    #HELPERS
    def _find_by_id(self, crud: MongoCrud, id_str) -> dict | None:
        try:
            return crud.findOne({"_id": ObjectId(id_str)})
        except (InvalidId, TypeError):
            return None

    @staticmethod
    def _serializar(doc: dict | None) -> dict | None:
        """Convierte el _id (ObjectId) a str para que el GUI trabaje solo con strings."""
        if doc is None:
            return None
        doc = dict(doc)
        doc["_id"] = str(doc["_id"])
        return doc

    #CONSULTAS
    def buscar_usuario_por_documento(self, documento: str) -> dict | None:
        return self._serializar(self.user.findOne({"documento": documento}))

    def peliculas_activas(self) -> list[dict]:
        return [self._serializar(m) for m in self.movie.findMany({"activa": True}, sort=[("nombre", 1)])]

    def funciones_por_pelicula(self, pelicula_id: str, solo_futuras: bool = True) -> list[dict]:
        filtro = {"pelicula_id": pelicula_id}
        if solo_futuras:
            filtro["horario"] = {"$gte": datetime.now()}
        funciones = self.function.findMany(filtro, sort=[("horario", 1)])
        return [self._serializar(f) for f in funciones]

    def obtener_funcion(self, funcion_id: str) -> dict | None:
        """Refrescar el mapa de asientos = volver a llamar a esto."""
        return self._serializar(self._find_by_id(self.function, funcion_id))

    def historial_usuario(self, usuario_id: str) -> list[dict]:
        usuario = self._find_by_id(self.user, usuario_id)
        if usuario is None:
            return []
        ids = []
        for t in usuario.get("historial_compras", []):
            try:
                ids.append(ObjectId(t))
            except (InvalidId, TypeError):
                continue
        if not ids:
            return []
        return [self._serializar(t) for t in self.transaction.findMany({"_id": {"$in": ids}},
                                                                       sort=[("fecha", -1)])]

    #COMPRA
    def _reservar_asientos(self, funcion_oid, asientos: list[str]) -> bool:
        # El filtro y la modificación van en UNA operación atómica: si alguien se llevó
        # un asiento, el filtro ya no coincide y no se modifica nada.
        return self.function.updateOne(
            {"_id": funcion_oid, "asientos_disponibles": {"$all": asientos}},
            {"$addToSet": {"asientos_ocupados": {"$each": asientos}},
             "$pull": {"asientos_disponibles": {"$in": asientos}}},
        )

    def _liberar_asientos(self, funcion_oid, asientos: list[str]) -> bool:
        return self.function.updateOne(
            {"_id": funcion_oid},
            {"$pull": {"asientos_ocupados": {"$in": asientos}},
             "$addToSet": {"asientos_disponibles": {"$each": asientos}}},
        )

    def procesar_compra(self, usuario_id: str, funcion_id: str,
                        asientos: list[str], metodo_pago: MetodoPago) -> dict | None:
        # quita repetidos conservando el orden
        asientos = list(dict.fromkeys(asientos))
        if not asientos:
            print("Error: debes elegir al menos un asiento.")
            return None

        # Existencia
        usuario = self._find_by_id(self.user, usuario_id)
        funcion = self._find_by_id(self.function, funcion_id)
        if usuario is None or funcion is None:
            print("Error: el usuario o la función no existen.")
            return None

        # Total calculado por el servidor y validación previa
        total = funcion["precio"] * len(asientos)
        try:
            transaccion = Transaction(
                usuario_id=usuario_id,
                funcion_id=funcion_id,
                asientos=asientos,
                total=total,
                metodo_pago=metodo_pago,
                estado=EstadoCompra.PAGADA,
                fecha=datetime.now(),
            )
        except ValidationError as e:
            print(f"Los datos de la compra no son válidos: {e}")
            return None

        # Reservar (si devuelve False, alguien se llevó un asiento o no existe)
        if not self._reservar_asientos(funcion["_id"], asientos):
            print("Error: uno o más asientos ya no están disponibles.")
            return None

        # Insertar la transacción; si falla, compensar
        transaccion_id = self.transaction.insertOneReturnId(transaccion.model_dump())
        if transaccion_id is None:
            self._liberar_asientos(funcion["_id"], asientos)
            print("Error: no se pudo registrar la compra; asientos liberados.")
            return None

        # Historial del usuario
        if not self.user.updateOne({"_id": usuario["_id"]},
                                   {"$push": {"historial_compras": str(transaccion_id)}}):
            print("Aviso: la compra se registró, pero no se actualizó el historial.")

        # Recibo
        pelicula = self._find_by_id(self.movie, funcion["pelicula_id"])
        sala = self._find_by_id(self.auditorium, funcion["auditorium_id"])
        return {
            "transaccion_id": str(transaccion_id),
            "usuario": usuario["nombre"],
            "pelicula": pelicula["nombre"] if pelicula else "(desconocida)",
            "sala": sala["nombre"] if sala else "(desconocida)",
            "horario": funcion["horario"],
            "asientos": asientos,
            "total": total,
            "metodo_pago": metodo_pago.value,
        }
    
    def listar_auditorios(self) -> list[dict]:
        return [self._serializar(a) for a in self.auditorium.findMany({}, sort=[("nombre", 1)])]

    def listar_todas_peliculas(self) -> list[dict]:
        return [self._serializar(m) for m in self.movie.findMany({}, sort=[("nombre", 1)])]