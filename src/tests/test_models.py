import pytest
from pydantic import ValidationError

from models.users import User
from models.movies import Movie
from models.auditorium import Auditorium
from models.funciones import Funcion
from models.transactions import Transaction
from utils.enum.metodoPago import MetodoPago
from utils.enum.estadoCmpra import EstadoCompra


# ---------------- User ----------------

def test_user_valido(valid_user):
    user = User(**valid_user)
    assert user.nombre == "Carlos Ramírez"
    assert user.historial_compras == []


def test_user_correo_invalido(valid_user):
    valid_user["correo_electronico"] = "esto-no-es-un-correo"
    with pytest.raises(ValidationError):
        User(**valid_user)


def test_user_rechaza_campos_extra(valid_user):
    # model_config extra="forbid"
    valid_user["campo_inventado"] = "x"
    with pytest.raises(ValidationError):
        User(**valid_user)


def test_user_falta_campo_obligatorio(valid_user):
    del valid_user["documento"]
    with pytest.raises(ValidationError):
        User(**valid_user)


def test_user_listas_por_defecto_son_independientes(valid_user):
    # Es el motivo de usar Field(default_factory=list)
    del valid_user["preferencias_peliculas"]
    del valid_user["historial_compras"]
    u1, u2 = User(**valid_user), User(**valid_user)
    u1.historial_compras.append("compra1")
    assert u2.historial_compras == []


# ---------------- Movie ----------------

def test_movie_valida(valid_movie):
    assert Movie(**valid_movie).activa is True


def test_movie_incompleta_falla():
    # Es exactamente lo que le pasa a test_data.py: solo trae "nombre"
    with pytest.raises(ValidationError):
        Movie(nombre="Coco")


def test_movie_duracion_no_numerica(valid_movie):
    valid_movie["duracion"] = "larga"
    with pytest.raises(ValidationError):
        Movie(**valid_movie)


# ---------------- Auditorium ----------------

def test_auditorium_valido(valid_auditorium):
    a = Auditorium(**valid_auditorium)
    assert (a.fila, a.columna) == (10, 12)


def test_auditorium_incompleto_falla():
    with pytest.raises(ValidationError):
        Auditorium(nombre="Sala VIP")


# ---------------- Funcion ----------------

def test_funcion_valida_con_listas_vacias(valid_function):
    f = Funcion(**valid_function)
    assert f.asientos_ocupados == []
    assert f.asientos_disponibles == []


def test_funcion_tiene_auditorium_id_y_no_sala_id(valid_function):
    # Documenta el bug de cine_service.function_creation
    f = Funcion(**valid_function)
    assert hasattr(f, "auditorium_id")
    assert not hasattr(f, "sala_id")


def test_funcion_horario_invalido(valid_function):
    valid_function["horario"] = "no es una fecha"
    with pytest.raises(ValidationError):
        Funcion(**valid_function)


# ---------------- Transaction ----------------

def test_transaction_valida(valid_transaction):
    t = Transaction(**valid_transaction)
    assert t.metodo_pago is MetodoPago.TARJETA
    assert t.estado is EstadoCompra.PAGADA


def test_transaction_metodo_pago_invalido(valid_transaction):
    valid_transaction["metodo_pago"] = "Bitcoin"
    with pytest.raises(ValidationError):
        Transaction(**valid_transaction)


def test_transaction_estado_invalido(valid_transaction):
    valid_transaction["estado"] = "en_limbo"
    with pytest.raises(ValidationError):
        Transaction(**valid_transaction)


@pytest.mark.parametrize("estado", ["pendiente", "pagada", "cancelada"])
def test_transaction_acepta_todos_los_estados(valid_transaction, estado):
    valid_transaction["estado"] = estado
    assert Transaction(**valid_transaction).estado.value == estado