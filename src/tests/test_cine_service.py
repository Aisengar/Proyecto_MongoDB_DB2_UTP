import pytest

from services.cine_service import CineService


class FakeMongoCrud:
    """Reemplazo en memoria de MongoCrud: solo lo que CineService necesita."""

    def __init__(self, url, db, collection):
        self.docs = []

    def insertOne(self, data):
        self.docs.append(dict(data))
        return True

    def findOne(self, filtro):
        for doc in self.docs:
            if all(doc.get(k) == v for k, v in filtro.items()):
                return doc
        return None


@pytest.fixture
def cine(monkeypatch):
    monkeypatch.setattr("services.cine_service.MongoCrud", FakeMongoCrud)
    return CineService()


# ---------------- Usuarios ----------------

def test_user_creation_ok(cine, valid_user):
    assert cine.user_creation(valid_user) is True
    assert len(cine.user.docs) == 1
    assert cine.user.docs[0]["documento"] == "1001"


def test_user_creation_duplicado_por_documento(cine, valid_user):
    assert cine.user_creation(valid_user) is True
    assert cine.user_creation(valid_user) is False
    assert len(cine.user.docs) == 1  # no se inserto el duplicado


def test_user_creation_datos_invalidos(cine, valid_user):
    valid_user["correo_electronico"] = "malo"
    assert cine.user_creation(valid_user) is False
    assert cine.user.docs == []


# ---------------- Peliculas ----------------

def test_movie_creation_ok(cine, valid_movie):
    assert cine.movie_creation(valid_movie) is True


def test_movie_creation_duplicada_por_nombre(cine, valid_movie):
    cine.movie_creation(valid_movie)
    assert cine.movie_creation(valid_movie) is False
    assert len(cine.movie.docs) == 1


def test_movie_creation_incompleta(cine):
    # Lo mismo que le pasa a tu test_data.py
    assert cine.movie_creation({"nombre": "Coco"}) is False


# ---------------- Auditorios ----------------

def test_auditorium_creation_ok(cine, valid_auditorium):
    assert cine.auditorium_creation(valid_auditorium) is True


def test_auditorium_creation_duplicado(cine, valid_auditorium):
    cine.auditorium_creation(valid_auditorium)
    assert cine.auditorium_creation(valid_auditorium) is False


def test_auditorium_creation_incompleto(cine):
    assert cine.auditorium_creation({"nombre": "Sala VIP"}) is False


# ---------------- Transacciones ----------------

def test_transaction_creation_ok(cine, valid_transaction):
    assert cine.transaction_creation(valid_transaction) is True


def test_transaction_creation_duplicada(cine, valid_transaction):
    cine.transaction_creation(valid_transaction)
    assert cine.transaction_creation(valid_transaction) is False


def test_transaction_creation_metodo_pago_invalido(cine, valid_transaction):
    valid_transaction["metodo_pago"] = "Bitcoin"
    assert cine.transaction_creation(valid_transaction) is False


# ---------------- Funciones ----------------

def test_function_creation_ok(cine, valid_function):
    # FALLA hasta que cambies `sala_id` por `auditorium_id` en cine_service.py
    assert cine.function_creation(valid_function) is True
    assert len(cine.function.docs) == 1


def test_function_creation_duplicada(cine, valid_function):
    cine.function_creation(valid_function)
    assert cine.function_creation(valid_function) is False


def test_function_creation_datos_invalidos(cine, valid_function):
    del valid_function["precio"]
    assert cine.function_creation(valid_function) is False


@pytest.mark.xfail(reason="Diseño: el duplicado solo mira pelicula+sala, no el horario", strict=False)
def test_misma_pelicula_misma_sala_distinto_horario_deberia_permitirse(cine, valid_function):
    from datetime import datetime
    cine.function_creation(valid_function)
    otra = dict(valid_function, horario=datetime(2026, 11, 20, 21, 0))
    assert cine.function_creation(otra) is True