from pymongo import MongoClient, ASCENDING


class MongoCrud:
    client = None

    def __init__(self, url: str, mongo_db: str, collection: str):
        self.url = url
        if MongoCrud.client is None:
            MongoCrud.client = MongoClient(url)
        self.client = MongoCrud.client
        self.db = self.client[mongo_db]
        self.collection_name = self.db[collection]

    def check_connection(self) -> bool:
        try:
            self.client.admin.command("ping")
            print("Conexión con MongoDB Atlas exitosa.")
            return True
        except Exception as e:
            print(f"Error al conectar con MongoDB: {e}")
            return False

    def insertAll(self, data: list[dict]) -> bool:
        if not data or not isinstance(data, list):
            print("No hay datos válidos para insertar.")
            return False
        try:
            resultado = self.collection_name.insert_many(data)
            print(f"Se ingresaron {len(resultado.inserted_ids)} datos con éxito.")
            return True
        except Exception as e:
            print("Ocurrió un problema con el ingreso de la información: ", e)
            return False

    def insertOne(self, data: dict) -> bool:
        if not data or not isinstance(data, dict):
            print("No hay un diccionario válido para insertar.")
            return False
        try:
            resultado = self.collection_name.insert_one(data)
            print(f"Dato ingresado con éxito. ID: {resultado.inserted_id}")
            return True
        except Exception as e:
            print("Ocurrió un problema con el ingreso de la información: ", e)
            return False

    def insertOneReturnId(self, data: dict):
        if not data or not isinstance(data, dict):
            print("No hay un diccionario válido para insertar.")
            return None
        try:
            return self.collection_name.insert_one(data).inserted_id
        except Exception as e:
            print("Ocurrió un problema con el ingreso de la información: ", e)
            return None

    def findAll(self) -> list[dict]:
        try:
            return list(self.collection_name.find())
        except Exception as e:
            print("No se pudo obtener la información: ", e)
            return []

    def findMany(self, filtro: dict | None = None, sort: list | None = None) -> list[dict]:
        try:
            cursor = self.collection_name.find(filtro or {})
            if sort:
                cursor = cursor.sort(sort)
            return list(cursor)
        except Exception as e:
            print("No se pudo obtener la información: ", e)
            return []

    def findOne(self, filtro: dict) -> dict | None:
        """
        Recibe un diccionario como filtro.
        """
        try:
            return self.collection_name.find_one(filtro)
        except Exception as e:
            print("Ocurrió un error al buscar el documento: ", e)
            return None

    def updateOne(self, filter: dict, new_data: dict) -> bool:
        try:
            result = self.collection_name.update_one(filter, new_data)
            if result.modified_count > 0:
                print("Documento actualizado con éxito.")
                return True
            print("No se encontró el documento o los datos eran idénticos.")
            return False
        except Exception as e:
            print("Error al actualizar el documento: ", e)
            return False

    def deleteOne(self, filtro: dict) -> bool:
        try:
            resultado = self.collection_name.delete_one(filtro)
            if resultado.deleted_count > 0:
                print("Documento eliminado con éxito.")
                return True
            print("No se encontró ningún documento para eliminar con ese filtro.")
            return False
        except Exception as e:
            print("Error al eliminar el documento: ", e)
            return False

    def createUniqueIndex(self, fields: list[str]) -> bool:
        try:
            self.collection_name.create_index([(field, ASCENDING) for field in fields], unique=True)
            return True
        except Exception as e:
            print(f"No se pudo crear el índice único sobre {fields}: {e}")
            return False