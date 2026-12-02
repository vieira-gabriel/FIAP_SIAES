from abc import ABC, abstractmethod

from domain.entities.notificacao_orcamento import NotificacaoOrcamento


class NotificacaoOrcamentoRepository(ABC):
    @abstractmethod
    async def salvar(self, notificacao: NotificacaoOrcamento) -> None:
        """Só insere: a notificação registrada não muda (RF-28)."""

    @abstractmethod
    async def buscar_por_id_notificacao(
        self, id_notificacao: str
    ) -> NotificacaoOrcamento | None: ...
