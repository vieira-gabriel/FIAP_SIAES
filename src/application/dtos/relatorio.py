from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID


@dataclass(frozen=True)
class TempoMedioDTO:
    periodo: str
    quantidade: int
    tempo_medio: timedelta


@dataclass(frozen=True)
class TempoMedioDoMecanicoDTO:
    periodo: str
    mecanico_id: UUID
    mecanico_nome: str | None
    quantidade: int
    tempo_medio: timedelta


@dataclass(frozen=True)
class RelatorioDeTemposDTO:
    execucao: tuple[TempoMedioDoMecanicoDTO, ...]
    espera_por_peca: tuple[TempoMedioDTO, ...]
    total: tuple[TempoMedioDTO, ...]
