from application.use_cases.decidir_orcamento_por_notificacao import DecidirOrcamentoPorNotificacao
from presentation.presenters.notificacao_orcamento import apresentar_notificacao_orcamento
from presentation.schemas.webhook import NotificacaoOrcamentoRequest, NotificacaoOrcamentoResponse


async def decidir_orcamento_por_notificacao_controller(
    dados: NotificacaoOrcamentoRequest,
    caso_de_uso: DecidirOrcamentoPorNotificacao,
) -> NotificacaoOrcamentoResponse:
    notificacao = await caso_de_uso.executar(dados.id_notificacao, dados.numero_os, dados.decisao)
    return apresentar_notificacao_orcamento(notificacao)
