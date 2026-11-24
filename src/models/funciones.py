
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
 
 
class Funcion(BaseModel):
    model_config = ConfigDict(extra="forbid")
 
    pelicula_id: str
    auditorium_id: str
    horario: datetime
    precio: int = Field(gt=0)
    capacidad: int = 0
    asientos_ocupados: list[str] = Field(default_factory=list)
    asientos_disponibles: list[str] = Field(default_factory=list)

