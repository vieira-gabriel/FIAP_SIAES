from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID


@dataclass(frozen=True)
class TempoMedio:
    periodo: str
    quantidade: int
    tempo_medio: timedelta


@dataclass(frozen=True)
class TempoMedioDoMecanico:
    periodo: str
    mecanico_id: UUID
    mecanico_nome: str | None
    quantidade: int
    tempo_medio: timedelta


@dataclass(frozen=True)
class RelatorioDeTempos:
    execucao: list[TempoMedioDoMecanico]
    espera_por_peca: list[TempoMedio]
    total: list[TempoMedio]
