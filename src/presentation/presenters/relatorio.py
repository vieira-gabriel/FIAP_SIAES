from application.dtos.relatorio import (
    RelatorioDeTemposDTO,
    TempoMedioDoMecanicoDTO,
    TempoMedioDTO,
)
from presentation.schemas.relatorio import (
    RelatorioDeTemposResponse,
    TempoMedioDoMecanicoResponse,
    TempoMedioResponse,
)


def _apresentar_tempo_medio(tempo: TempoMedioDTO) -> TempoMedioResponse:
    return TempoMedioResponse(
        periodo=tempo.periodo,
        quantidade_os=tempo.quantidade,
        tempo_medio_segundos=tempo.tempo_medio.total_seconds(),
    )


def _apresentar_tempo_do_mecanico(tempo: TempoMedioDoMecanicoDTO) -> TempoMedioDoMecanicoResponse:
    return TempoMedioDoMecanicoResponse(
        periodo=tempo.periodo,
        quantidade_os=tempo.quantidade,
        tempo_medio_segundos=tempo.tempo_medio.total_seconds(),
        mecanico_id=tempo.mecanico_id,
        mecanico_nome=tempo.mecanico_nome,
    )


def apresentar_relatorio_de_tempos(relatorio: RelatorioDeTemposDTO) -> RelatorioDeTemposResponse:
    return RelatorioDeTemposResponse(
        execucao=[_apresentar_tempo_do_mecanico(t) for t in relatorio.execucao],
        espera_por_peca=[_apresentar_tempo_medio(t) for t in relatorio.espera_por_peca],
        total=[_apresentar_tempo_medio(t) for t in relatorio.total],
    )
