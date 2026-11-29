from uuid import UUID

from pydantic import BaseModel, Field


class TempoMedioResponse(BaseModel):
    periodo: str = Field(description="Mês da finalização das OS, no formato AAAA-MM (UTC).")
    quantidade_os: int = Field(description="OS que entraram na média.")
    tempo_medio_segundos: float


class TempoMedioDoMecanicoResponse(TempoMedioResponse):
    mecanico_id: UUID
    mecanico_nome: str | None


class RelatorioDeTemposResponse(BaseModel):
    execucao: list[TempoMedioDoMecanicoResponse] = Field(
        description="Tempo médio de execução por mês e por mecânico responsável."
    )
    espera_por_peca: list[TempoMedioResponse] = Field(
        description="Tempo médio de espera por peça por mês, só das OS que esperaram."
    )
    total: list[TempoMedioResponse] = Field(
        description="Tempo médio da abertura à finalização por mês."
    )
