from application.dtos.notificacao_orcamento import NotificacaoOrcamentoDTO
from presentation.schemas.webhook import NotificacaoOrcamentoResponse


def apresentar_notificacao_orcamento(
    notificacao: NotificacaoOrcamentoDTO,
) -> NotificacaoOrcamentoResponse:
    return NotificacaoOrcamentoResponse(
        numero_os=notificacao.numero_os,
        status=notificacao.status.value,
        id_notificacao=notificacao.id_notificacao,
        processada_em=notificacao.processada_em,
    )
