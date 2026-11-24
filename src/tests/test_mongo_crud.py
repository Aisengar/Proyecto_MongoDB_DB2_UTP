from unittest.mock import MagicMock

import mongomock
import pytest

from connection.db.mongo_atlas import MongoCrud


@pytest.fixture
def crud(monkeypatch):
    # Cambiamos el MongoClient real por uno en memoria
    monkeypatch.setattr("connection.db.mongo_atlas.MongoClient", mongomock.MongoClient)
    return MongoCrud("mongodb://fake", "test_db", "items")


# ---------------- Singleton ----------------

def test_el_cliente_se_comparte_entre_instancias(monkeypatch):
    monkeypatch.setattr("connection.db.mongo_atlas.MongoClient", mongomock.MongoClient)
    a = MongoCrud("mongodb://fake", "db", "col_a")
    b = MongoCrud("mongodb://fake", "db", "col_b")
    assert a.client is b.client


# ---------------- check_connection ----------------

def test_check_connection_ok(crud):
    crud.client = MagicMock()
    assert crud.check_connection() is True


def test_check_connection_falla(crud):
    crud.client = MagicMock()
    crud.client.admin.command.side_effect = Exception("sin red")
    assert crud.check_connection() is False


# ---------------- insertOne / insertAll ----------------

def test_insert_one_ok(crud):
    assert crud.insertOne({"nombre": "Ana"}) is True
    assert crud.findOne({"nombre": "Ana"}) is not None


@pytest.mark.parametrize("dato", [{}, None, "texto", ["lista"]])
def test_insert_one_rechaza_datos_invalidos(crud, dato):
    assert crud.insertOne(dato) is False


def test_insert_all_ok(crud):
    assert crud.insertAll([{"n": 1}, {"n": 2}, {"n": 3}]) is True
    assert len(crud.findAll()) == 3


@pytest.mark.parametrize("dato", [[], None, {"n": 1}])
def test_insert_all_rechaza_datos_invalidos(crud, dato):
    assert crud.insertAll(dato) is False


# ---------------- find ----------------

def test_find_all_vacio(crud):
    assert crud.findAll() == []


def test_find_one_existente_y_no_existente(crud):
    crud.insertOne({"correo": "a@a.com"})
    assert crud.findOne({"correo": "a@a.com"})["correo"] == "a@a.com"
    assert crud.findOne({"correo": "nadie@a.com"}) is None


# ---------------- updateOne ----------------

def test_update_one_modifica(crud):
    crud.insertOne({"nombre": "Ana", "edad": 20})
    assert crud.updateOne({"nombre": "Ana"}, {"$set": {"edad": 21}}) is True
    assert crud.findOne({"nombre": "Ana"})["edad"] == 21


def test_update_one_sin_coincidencias(crud):
    assert crud.updateOne({"nombre": "Fantasma"}, {"$set": {"edad": 1}}) is False


def test_update_one_datos_identicos_devuelve_false(crud):
    # Documenta una decision de diseño: "encontrado pero sin cambios" tambien es False,
    # porque usas modified_count y no matched_count.
    crud.insertOne({"nombre": "Ana", "edad": 20})
    assert crud.updateOne({"nombre": "Ana"}, {"$set": {"edad": 20}}) is False


# ---------------- deleteOne ----------------

def test_delete_one_ok(crud):
    crud.insertOne({"nombre": "Ana"})
    assert crud.deleteOne({"nombre": "Ana"}) is True
    assert crud.findOne({"nombre": "Ana"}) is None


def test_delete_one_inexistente(crud):
    assert crud.deleteOne({"nombre": "Fantasma"}) is False