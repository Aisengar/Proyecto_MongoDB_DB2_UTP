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
        self.user.createUniqueIndex(["correo_electronico"])
        self.movie.createUniqueIndex(["nombre"])
        self.auditorium.createUniqueIndex(["nombre"])
        self.function.createUniqueIndex(["auditorium_id", "horario"])

    #CREACIÓN
    def user_creation(self, user_data: dict) -> bool:
        correo = user_data.get("correo_electronico","").strip().lower()
        if self.user.findOne({"correo_electronico": correo}) is not None:
            print("Error: el Correo electronico ya existe")
            return False
        datos = {**user_data, "correo_electronico": correo}
        return self._creation(self.user, User, datos, ["documento"], "Usuario")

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

    #EDICIÓN Y ELIMINACIÓN
    def movie_update(self, pelicula_id: str, cambios: dict) -> tuple[bool, str]:
        return self._update(self.movie, Movie, pelicula_id, cambios, ["nombre"], "La película")

    def auditorium_update(self, auditorium_id: str, cambios: dict) -> tuple[bool, str]:
        """Las funciones ya creadas conservan sus asientos (son una 'foto' de la sala)."""
        return self._update(self.auditorium, Auditorium, auditorium_id, cambios, ["nombre"], "La sala")

    def function_update(self, funcion_id: str, horario: datetime, precio: int) -> tuple[bool, str]:
        """Solo cambia horario y precio. Con entradas vendidas, el horario queda fijo."""
        funcion = self._find_by_id(self.function, funcion_id)
        if funcion is None:
            return False, "La función ya no existe."
        condicion = {}
        if horario != funcion["horario"]:
            if funcion["asientos_ocupados"]:
                return False, "No se puede cambiar el horario: la función ya tiene entradas vendidas."
            # Va en el filtro por si alguien compra justo antes de guardar
            condicion = {"asientos_ocupados": []}
        return self._update(self.function, Funcion, funcion_id, {"horario": horario, "precio": precio},
                            ["auditorium_id", "horario"], "La función", condicion)

    def movie_delete(self, pelicula_id: str) -> tuple[bool, str]:
        if self.function.findOne({"pelicula_id": pelicula_id}) is not None:
            return False, ("La película tiene funciones asociadas. Elimínalas primero o "
                           "desactiva la película para quitarla de la cartelera.")
        return self._delete(self.movie, pelicula_id, "La película")

    def auditorium_delete(self, auditorium_id: str) -> tuple[bool, str]:
        if self.function.findOne({"auditorium_id": auditorium_id}) is not None:
            return False, "La sala tiene funciones asociadas. Elimínalas primero."
        return self._delete(self.auditorium, auditorium_id, "La sala")

    def function_delete(self, funcion_id: str) -> tuple[bool, str]:
        funcion = self._find_by_id(self.function, funcion_id)
        if funcion is not None and funcion["asientos_ocupados"]:
            return False, "No se puede eliminar: la función ya tiene entradas vendidas."
        # El filtro repite la condición por si alguien compra justo antes de borrar
        return self._delete(self.function, funcion_id, "La función", {"asientos_ocupados": []})

    def _update(self, crud: MongoCrud, model_class, id_str: str, cambios: dict,
                unique_fields: list[str], entity_name: str,
                condicion: dict | None = None) -> tuple[bool, str]:
        actual = self._find_by_id(crud, id_str)
        if actual is None:
            return False, f"{entity_name} ya no existe."
        oid = actual.pop("_id")
        try:
            validado = model_class(**{**actual, **cambios})
        except ValidationError as e:
            print(f"Los datos no son válidos: {e}")
            return False, "Los datos no son válidos."
        filtro = {campo: getattr(validado, campo) for campo in unique_fields}
        if crud.findOne({**filtro, "_id": {"$ne": oid}}) is not None:
            if "horario" in unique_fields:
                return False, "La sala ya tiene otra función en ese horario."
            return False, "Ya existe otro registro con ese nombre."
        nuevos = {campo: getattr(validado, campo) for campo in cambios}
        # updateOne devuelve False si los datos son idénticos, pero eso no es un error
        if all(actual.get(campo) == valor for campo, valor in nuevos.items()):
            return True, "No había cambios por guardar."
        if not crud.updateOne({"_id": oid, **(condicion or {})}, {"$set": nuevos}):
            return False, "No se pudieron guardar los cambios. Actualiza la lista e intenta de nuevo."
        return True, "Cambios guardados."

    def _delete(self, crud: MongoCrud, id_str: str, entity_name: str,
                condicion: dict | None = None) -> tuple[bool, str]:
        actual = self._find_by_id(crud, id_str)
        if actual is None:
            return False, f"{entity_name} ya no existe."
        if not crud.deleteOne({"_id": actual["_id"], **(condicion or {})}):
            return False, "No se pudo eliminar. Actualiza la lista e intenta de nuevo."
        return True, "Registro eliminado."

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

    def procesar_compra(self, usuario_id: str, funcion_id: str, asientos: list[str], metodo_pago: MetodoPago) -> dict | None:
        asientos = list(dict.fromkeys(asientos))
        if not asientos:
            print("Error: debes elegir al menos un asiento.")
            return None

        usuario = self._find_by_id(self.user, usuario_id)
        funcion = self._find_by_id(self.function, funcion_id)
        if usuario is None or funcion is None:
            print("Error: el usuario o la función no existen.")
            return None
        if funcion["horario"] <= datetime.now():
            print("Error: la funcion ya comenso")
            return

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

        if not self._reservar_asientos(funcion["_id"], asientos):
            print("Error: uno o más asientos ya no están disponibles.")
            return None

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

    def listar_funciones(self) -> list[dict]:
        """Todas las funciones (también las pasadas) con el nombre de su película y su sala."""
        peliculas = {p["_id"]: p["nombre"] for p in self.listar_todas_peliculas()}
        salas = {a["_id"]: a["nombre"] for a in self.listar_auditorios()}
        funciones = [self._serializar(f) for f in self.function.findMany({}, sort=[("horario", -1)])]
        for f in funciones:
            f["pelicula"] = peliculas.get(f["pelicula_id"], "(desconocida)")
            f["sala"] = salas.get(f["auditorium_id"], "(desconocida)")
        return funciones
