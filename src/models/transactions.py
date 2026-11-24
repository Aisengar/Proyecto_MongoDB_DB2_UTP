from pydantic import BaseModel, Field, ConfigDict
from utils.enum.metodoPago import MetodoPago
from utils.enum.estadoCmpra import EstadoCompra
from datetime import datetime


class Transaction(BaseModel):
    model_config = ConfigDict(extra="forbid", use_enum_values=True)

    usuario_id: str
    funcion_id: str
    asientos: list[str] = Field(min_length=1)
    total: int
    metodo_pago: MetodoPago
    estado: EstadoCompra
    fecha: datetime