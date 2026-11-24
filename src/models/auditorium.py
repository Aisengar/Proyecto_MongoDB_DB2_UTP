from pydantic import BaseModel, Field, ConfigDict


class Auditorium(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str
    fila: int = Field(ge=1, le=26)
    columna: int = Field(ge=1)