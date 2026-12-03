from dataclasses import dataclass, field
from datetime import UTC, datetime

from domain.exceptions import NotificacaoDivergente, NotificacaoOrcamentoInvalida
from domain.value_objects.decisao_orcamento import DecisaoOrcamento
from domain.value_objects.numero_os import NumeroOS
from domain.value_objects.status_os import StatusOS
from domain.value_objects.texto_livre import exigir_sem_marcacao

_TAMANHO_MAXIMO_DO_ID = 100


@dataclass(frozen=True)
class NotificacaoOrcamento:
    """Notificação de decisão do orçamento recebida pelo webhook (RF-28, ADR 0007).

    Gravada na mesma transação da decisão; o `id_notificacao`, único, é o que torna o reenvio
    idempotente. O `status_resultante` é o status da OS depois da decisão.
    """

    id_notificacao: str
    numero_os: NumeroOS
    decisao: DecisaoOrcamento
    status_resultante: StatusOS
    recebida_em: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self):
        if not isinstance(self.id_notificacao, str) or not self.id_notificacao.strip():
            raise NotificacaoOrcamentoInvalida("o identificador da notificação é obrigatório")
        if len(self.id_notificacao) > _TAMANHO_MAXIMO_DO_ID:
            raise NotificacaoOrcamentoInvalida(
                f"o identificador tem no máximo {_TAMANHO_MAXIMO_DO_ID} caracteres"
            )
        exigir_sem_marcacao(NotificacaoOrcamentoInvalida, id_notificacao=self.id_notificacao)
        if not isinstance(self.numero_os, NumeroOS):
            raise NotificacaoOrcamentoInvalida("o número da OS é obrigatório")
        if not isinstance(self.decisao, DecisaoOrcamento):
            raise NotificacaoOrcamentoInvalida("a decisão deve ser APROVADO ou RECUSADO")
        if not isinstance(self.status_resultante, StatusOS):
            raise NotificacaoOrcamentoInvalida("o status resultante da OS é obrigatório")
        if not isinstance(self.recebida_em, datetime) or self.recebida_em.tzinfo is None:
            raise NotificacaoOrcamentoInvalida("o momento do recebimento precisa do fuso horário")

    def exigir_mesmo_conteudo(self, numero_os: NumeroOS, decisao: DecisaoOrcamento) -> None:
        """O reenvio só é idempotente com a mesma OS e a mesma decisão (RF-28)."""
        if (numero_os, decisao) != (self.numero_os, self.decisao):
            raise NotificacaoDivergente(self.id_notificacao)
