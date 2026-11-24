from pydantic import BaseModel,Field,EmailStr,ConfigDict
from typing import List
from datetime import datetime

class User(BaseModel):
    model_config = ConfigDict(extra="forbid")

    documento:str
    nombre:str
    correo_electronico:EmailStr
    preferencias_peliculas: List[str] = Field(default_factory=list)
    fecha_registro:datetime
    historial_compras: list[str] = Field(default_factory=list)
