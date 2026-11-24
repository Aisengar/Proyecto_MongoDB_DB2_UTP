import os

# Guardamos la URI real de pruebas (si existe) ANTES de pisar la variable.
TEST_MONGODB_URI = os.environ.get("TEST_MONGODB_URI")

# Forzamos una URI falsa para que env_conect.py no falle y para que
# ningun test pueda conectarse por accidente a tu Atlas de produccion.
# load_dotenv() NO sobreescribe variables ya definidas.
os.environ["MONGODB_URI"] = "mongodb://localhost:27017"

from datetime import datetime

import pytest

from connection.db.mongo_atlas import MongoCrud


@pytest.fixture(autouse=True)
def reset_mongo_singleton():
    """MongoCrud.client es una variable de clase: el primer test que la crea
    'contamina' a los demas. La reiniciamos antes y despues de cada test."""
    MongoCrud.client = None
    yield
    MongoCrud.client = None


# ---------- Datos validos reutilizables (funciones => dict nuevo cada vez) ----------

@pytest.fixture
def valid_user():
    return {
        "documento": "1001",
        "nombre": "Carlos Ramírez",
        "correo_electronico": "carlos@test.com",
        "preferencias_peliculas": ["Acción"],
        "fecha_registro": datetime(2026, 11, 18, 10, 0),
        "historial_compras": [],
    }


@pytest.fixture
def valid_movie():
    return {
        "nombre": "Interestelar",
        "genero": "Ciencia ficción",
        "duracion": 169,
        "descripcion": "Viaje espacial",
        "activa": True,
    }


@pytest.fixture
def valid_auditorium():
    return {"nombre": "Sala Principal", "fila": 10, "columna": 12}


@pytest.fixture
def valid_function():
    return {
        "pelicula_id": "mov1",
        "auditorium_id": "aud1",
        "horario": datetime(2026, 11, 20, 18, 0),
        "precio": 15000,
        "capacidad": 120,
    }


@pytest.fixture
def valid_transaction():
    return {
        "usuario_id": "u1",
        "funcion_id": "f1",
        "total": 30000,
        "metodo_pago": "Tarjeta",
        "estado": "pagada",
        "fecha": datetime(2026, 11, 18, 12, 0),
    }