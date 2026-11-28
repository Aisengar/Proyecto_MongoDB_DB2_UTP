from dotenv import load_dotenv
import os

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD") 

if not MONGODB_URI:
    raise ValueError("Error: MONGODB_URI no encontrada en el archivo .env")
