from pydantic import BaseModel,ConfigDict

class Movie(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str
    genero: str
    duracion: int
    descripcion: str
    activa: bool