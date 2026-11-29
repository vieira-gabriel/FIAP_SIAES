from uuid import UUID

from pydantic import BaseModel, Field


class AtualizarVeiculoRequest(BaseModel):
    """A placa pode vir com minúsculas, hífen ou espaços; o domínio a normaliza (RF-08)."""

    placa: str = Field(min_length=1, max_length=10, examples=["ABC-1D23"])
    marca: str = Field(min_length=1, max_length=100, examples=["Fiat"])
    modelo: str = Field(min_length=1, max_length=100, examples=["Uno"])
    ano: int = Field(examples=[2015])


class CadastrarVeiculoRequest(AtualizarVeiculoRequest):
    cliente_id: UUID = Field(examples=["3fa85f64-5717-4562-b3fc-2c963f66afa6"])


class VeiculoResponse(BaseModel):
    id: UUID
    cliente_id: UUID
    placa: str = Field(examples=["ABC1D23"])
    marca: str
    modelo: str
    ano: int
