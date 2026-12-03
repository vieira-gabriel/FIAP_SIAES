from dataclasses import dataclass
from datetime import datetime

from domain.entities.notificacao_orcamento import NotificacaoOrcamento
from domain.value_objects.status_os import StatusOS


@dataclass(frozen=True)
class NotificacaoOrcamentoDTO:
    """Resposta do webhook de decisão do orçamento; o reenvio devolve a original (RF-28)."""

    numero_os: str
    status: StatusOS
    id_notificacao: str
    processada_em: datetime

    @classmethod
    def de_entidade(cls, notificacao: NotificacaoOrcamento) -> "NotificacaoOrcamentoDTO":
        return cls(
            numero_os=notificacao.numero_os.valor,
            status=notificacao.status_resultante,
            id_notificacao=notificacao.id_notificacao,
            processada_em=notificacao.recebida_em,
        )
