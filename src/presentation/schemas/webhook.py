from datetime import datetime

from pydantic import BaseModel, Field

from domain.value_objects.decisao_orcamento import DecisaoOrcamento


class NotificacaoOrcamentoRequest(BaseModel):
    id_notificacao: str = Field(
        min_length=1,
        max_length=100,
        description="Identificador da notificação no sistema externo; o reenvio usa o mesmo.",
        examples=["pagamento-9f2c"],
    )
    numero_os: str = Field(min_length=1, max_length=20, examples=["529-7F3A9C2B"])
    decisao: DecisaoOrcamento = Field(examples=["APROVADO"])


class NotificacaoOrcamentoResponse(BaseModel):
    numero_os: str = Field(examples=["529-7F3A9C2B"])
    status: str = Field(examples=["AGUARDANDO_EXECUCAO"])
    id_notificacao: str = Field(examples=["pagamento-9f2c"])
    processada_em: datetime
