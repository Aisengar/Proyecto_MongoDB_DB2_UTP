import sys
from datetime import datetime, timedelta

from connection.db.mongo_atlas import MongoCrud
from services.cine_service import CineService

DB_PRUEBA = "cine_prueba_db"
fallos = []


# ---------- Utilidades ----------

def verificar(descripcion, obtenido, esperado):
    ok = obtenido == esperado
    print(f"  [{'OK' if ok else 'FALLO'}] {descripcion} -> {obtenido} (esperado: {esperado})")
    if not ok:
        fallos.append(descripcion)


def limpiar_base(cine):
    # Guardia: nunca borrar nada que no sea la base de prueba
    if cine.user.db.name != DB_PRUEBA:
        raise RuntimeError(f"Me niego a borrar '{cine.user.db.name}'")
    MongoCrud.client.drop_database(DB_PRUEBA)


def id_de(crud, filtro) -> str:
    """insertOne devuelve bool, no el _id. Lo buscamos y lo guardamos como str,
    porque tus modelos declaran pelicula_id, auditorium_id, etc. como str."""
    return str(crud.findOne(filtro)["_id"])


def generar_asientos(filas, columnas):
    return [f"{chr(65 + f)}{c + 1}" for f in range(filas) for c in range(columnas)]


# ---------- Datos ----------

USUARIOS = [
    {"documento": "1001", "nombre": "Carlos Ramírez", "correo_electronico": "carlos@test.com",
     "preferencias_peliculas": ["Acción", "Ciencia ficción"], "fecha_registro": datetime.now(), "historial_compras": []},
    {"documento": "1002", "nombre": "Laura Gómez", "correo_electronico": "laura@test.com",
     "preferencias_peliculas": ["Drama", "Romance"], "fecha_registro": datetime.now(), "historial_compras": []},
    {"documento": "1003", "nombre": "Andrés Torres", "correo_electronico": "andres@test.com",
     "preferencias_peliculas": ["Terror", "Suspenso"], "fecha_registro": datetime.now(), "historial_compras": []},
]

PELICULAS = [
    {"nombre": "Interestelar", "genero": "Ciencia ficción", "duracion": 169,
     "descripcion": "Un grupo de astronautas viaja a través de un agujero de gusano.", "activa": True},
    {"nombre": "Coco", "genero": "Animación", "duracion": 105,
     "descripcion": "Un niño llega a la Tierra de los Muertos.", "activa": True},
    {"nombre": "El Conjuro", "genero": "Terror", "duracion": 112,
     "descripcion": "Investigadores paranormales ayudan a una familia.", "activa": True},
    {"nombre": "Película retirada", "genero": "Drama", "duracion": 95,
     "descripcion": "Ya no está en cartelera.", "activa": False},
]

AUDITORIOS = [
    {"nombre": "Sala Principal", "fila": 10, "columna": 12},
    {"nombre": "Sala VIP", "fila": 5, "columna": 8},
]


# ---------- Pasos ----------

def paso_conexion(cine):
    print("\n== 1. Conexión ==")
    verificar("ping a Atlas", cine.user.check_connection(), True)


def paso_ingesta(cine):
    print("\n== 2. Ingesta (casos válidos) ==")
    for u in USUARIOS:
        verificar(f"usuario {u['nombre']}", cine.user_creation(u), True)
    for p in PELICULAS:
        verificar(f"película {p['nombre']}", cine.movie_creation(p), True)
    for a in AUDITORIOS:
        verificar(f"auditorio {a['nombre']}", cine.auditorium_creation(a), True)

    # Las funciones y transacciones necesitan los _id reales de lo ya insertado
    manana = datetime.now().replace(hour=18, minute=0, second=0, microsecond=0) + timedelta(days=1)
    plan = [
        ("Interestelar", "Sala Principal", manana, 15000),
        ("Coco", "Sala Principal", manana + timedelta(hours=3), 12000),
        ("El Conjuro", "Sala VIP", manana + timedelta(hours=2), 22000),
    ]
    for nombre_peli, nombre_sala, horario, precio in plan:
        sala = cine.auditorium.findOne({"nombre": nombre_sala})
        asientos = generar_asientos(sala["fila"], sala["columna"])
        funcion = {
            "pelicula_id": id_de(cine.movie, {"nombre": nombre_peli}),
            "auditorium_id": str(sala["_id"]),
            "horario": horario,
            "precio": precio,
            "capacidad": len(asientos),
            "asientos_ocupados": [],
            "asientos_disponibles": asientos,
        }
        verificar(f"función {nombre_peli} en {nombre_sala}", cine.function_creation(funcion), True)

    # Transacciones: una por estado
    f1 = id_de(cine.function, {"precio": 15000})
    f3 = id_de(cine.function, {"precio": 22000})
    u1 = id_de(cine.user, {"documento": "1001"})
    u2 = id_de(cine.user, {"documento": "1002"})
    u3 = id_de(cine.user, {"documento": "1003"})
    transacciones = [
        {"usuario_id": u1, "funcion_id": f1, "total": 30000, "metodo_pago": "Tarjeta",
         "estado": "pagada", "fecha": datetime.now()},
        {"usuario_id": u2, "funcion_id": f3, "total": 22000, "metodo_pago": "Efectivo",
         "estado": "pendiente", "fecha": datetime.now()},
        {"usuario_id": u3, "funcion_id": f1, "total": 15000, "metodo_pago": "Transferencia",
         "estado": "cancelada", "fecha": datetime.now()},
    ]
    for t in transacciones:
        verificar(f"transacción {t['estado']}", cine.transaction_creation(t), True)

    # updateOne real: la compra pagada ocupa los asientos A1 y A2
    reservar = ["A1", "A2"]
    ok = cine.function.updateOne(
        {"precio": 15000},
        {"$addToSet": {"asientos_ocupados": {"$each": reservar}},
         "$pull": {"asientos_disponibles": {"$in": reservar}}},
    )
    verificar("ocupar asientos A1 y A2 (updateOne)", ok, True)


def paso_casos_negativos(cine):
    print("\n== 3. Casos que DEBEN ser rechazados (los 'Error:' impresos son esperados) ==")
    verificar("usuario duplicado", cine.user_creation(dict(USUARIOS[0])), False)
    verificar("usuario con correo inválido",
              cine.user_creation(dict(USUARIOS[1], documento="9999", correo_electronico="malo")), False)
    verificar("película incompleta", cine.movie_creation({"nombre": "Sin campos"}), False)
    verificar("auditorio duplicado", cine.auditorium_creation(dict(AUDITORIOS[0])), False)

    sala = cine.auditorium.findOne({"nombre": "Sala Principal"})
    duplicada = {
        "pelicula_id": id_de(cine.movie, {"nombre": "Interestelar"}),
        "auditorium_id": str(sala["_id"]),
        "horario": datetime.now() + timedelta(days=3),
        "precio": 15000, "capacidad": 120,
    }
    verificar("función duplicada (misma película + sala)", cine.function_creation(duplicada), False)

    verificar("transacción con método de pago inválido", cine.transaction_creation({
        "usuario_id": "x", "funcion_id": "y", "total": 1, "metodo_pago": "Bitcoin",
        "estado": "pagada", "fecha": datetime.now()}), False)


def paso_verificacion(cine):
    print("\n== 4. Lo que realmente quedó guardado en Mongo ==")
    verificar("usuarios guardados", len(cine.user.findAll()), 3)
    verificar("películas guardadas", len(cine.movie.findAll()), 4)
    verificar("auditorios guardados", len(cine.auditorium.findAll()), 2)
    verificar("funciones guardadas", len(cine.function.findAll()), 3)
    verificar("transacciones guardadas", len(cine.transaction.findAll()), 3)

    t = cine.transaction.findOne({"total": 30000})
    verificar("tipo guardado de 'estado'", type(t["estado"]).__name__, "str")
    verificar("tipo guardado de 'fecha'", type(t["fecha"]).__name__, "datetime")

    f = cine.function.findOne({"precio": 15000})
    verificar("asientos ocupados", sorted(f["asientos_ocupados"]), ["A1", "A2"])
    verificar("asientos disponibles", len(f["asientos_disponibles"]), 118)
    verificar("A1 ya no está disponible", "A1" in f["asientos_disponibles"], False)


def main():
    cine = CineService(DB_PRUEBA)
    paso_conexion(cine)
    if fallos:
        sys.exit(1)

    print(f"\nLimpiando '{DB_PRUEBA}' para partir de cero...")
    limpiar_base(cine)

    paso_ingesta(cine)
    paso_casos_negativos(cine)
    paso_verificacion(cine)

    print("\n" + "=" * 50)
    if fallos:
        print(f"{len(fallos)} verificación(es) FALLARON:")
        for d in fallos:
            print(f"  - {d}")
        sys.exit(1)
    print("Todo OK. Revisa cine_prueba_db en Atlas para ver los documentos.")


if __name__ == "__main__":
    main()