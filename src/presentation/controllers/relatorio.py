from datetime import datetime

from application.use_cases.gerar_relatorio_de_tempos import GerarRelatorioDeTempos
from presentation.presenters.relatorio import apresentar_relatorio_de_tempos
from presentation.schemas.relatorio import RelatorioDeTemposResponse


async def relatorio_de_tempos_medios_controller(
    finalizadas_de: datetime | None,
    finalizadas_ate: datetime | None,
    caso_de_uso: GerarRelatorioDeTempos,
) -> RelatorioDeTemposResponse:
    return apresentar_relatorio_de_tempos(
        await caso_de_uso.executar(finalizadas_de, finalizadas_ate)
    )
