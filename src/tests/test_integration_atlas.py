import os
from uuid import uuid4

import pytest

from connection.db.mongo_atlas import MongoCrud
from tests.conftest import TEST_MONGODB_URI

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not TEST_MONGODB_URI, reason="Define TEST_MONGODB_URI para correr integracion"),
]


def test_ciclo_completo_contra_mongo_real():
    # Base de datos SEPARADA de "cine_db" para no ensuciar tus datos reales
    crud = MongoCrud(TEST_MONGODB_URI, "cine_db_test", f"tmp_{uuid4().hex[:8]}")
    try:
        assert crud.check_connection() is True
        assert crud.insertOne({"k": "v"}) is True
        assert crud.findOne({"k": "v"}) is not None
        assert crud.updateOne({"k": "v"}, {"$set": {"k": "w"}}) is True
        assert crud.deleteOne({"k": "w"}) is True
    finally:
        crud.collection_name.drop()  # limpieza siempre