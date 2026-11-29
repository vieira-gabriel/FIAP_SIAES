from datetime import datetime

from application.use_cases.aprovar_orcamento import AprovarOrcamento
from application.use_cases.consultar_os_publica import ConsultarOSPublica
from application.use_cases.rejeitar_orcamento import RejeitarOrcamento
from presentation.presenters.acompanhamento_publico import apresentar_acompanhamento
from presentation.schemas.acompanhamento_publico import (
    AcompanhamentoResponse,
    ConsultaPublicaRequest,
)


async def consultar_os_controller(
    dados: ConsultaPublicaRequest,
    momento_consulta: datetime,
    caso_de_uso: ConsultarOSPublica,
) -> AcompanhamentoResponse:
    return apresentar_acompanhamento(
        await caso_de_uso.executar(dados.numero, dados.documento, momento_consulta)
    )


async def aprovar_orcamento_controller(
    dados: ConsultaPublicaRequest,
    momento_consulta: datetime,
    caso_de_uso: AprovarOrcamento,
) -> AcompanhamentoResponse:
    return apresentar_acompanhamento(
        await caso_de_uso.executar(dados.numero, dados.documento, momento_consulta)
    )


async def rejeitar_orcamento_controller(
    dados: ConsultaPublicaRequest,
    momento_consulta: datetime,
    caso_de_uso: RejeitarOrcamento,
) -> AcompanhamentoResponse:
    return apresentar_acompanhamento(
        await caso_de_uso.executar(dados.numero, dados.documento, momento_consulta)
    )
