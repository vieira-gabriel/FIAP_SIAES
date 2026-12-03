from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class ConsultaPublicaRequest(BaseModel):
    numero: str = Field(min_length=1, max_length=20, examples=["529-7F3A9C2B"])
    documento: str = Field(min_length=1, max_length=20, examples=["529.982.247-25"])


class PecaPendenteResponse(BaseModel):
    nome: str
    quantidade: int


class AcompanhamentoResponse(BaseModel):
    """O que o cliente vê da OS: sem dados pessoais, sem preços unitários e sem histórico."""

    numero: str = Field(examples=["529-7F3A9C2B"])
    status: str = Field(examples=["AGUARDANDO_PECA"])
    servicos: list[str] = Field(examples=[["Troca de óleo"]])
    pecas_pendentes: list[PecaPendenteResponse]
    valor_total: Decimal | None
    estimativa_entrega: datetime | None
