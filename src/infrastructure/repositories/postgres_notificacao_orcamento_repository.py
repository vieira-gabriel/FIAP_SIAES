from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.notificacao_orcamento import NotificacaoOrcamento
from domain.repositories.notificacao_orcamento_repository import NotificacaoOrcamentoRepository
from domain.value_objects.numero_os import NumeroOS
from infrastructure.database.notificacao_orcamento_model import NotificacaoOrcamentoModel


class PostgresNotificacaoOrcamentoRepository(NotificacaoOrcamentoRepository):
    """Usa a sessão da unidade de trabalho; quem confirma a transação é ela (RNF-08)."""

    def __init__(self, sessao: AsyncSession):
        self._sessao = sessao

    async def salvar(self, notificacao: NotificacaoOrcamento) -> None:
        self._sessao.add(
            NotificacaoOrcamentoModel(
                id_notificacao=notificacao.id_notificacao,
                numero_os=notificacao.numero_os.valor,
                decisao=notificacao.decisao,
                status_resultante=notificacao.status_resultante,
                recebida_em=notificacao.recebida_em,
            )
        )

    async def buscar_por_id_notificacao(self, id_notificacao: str) -> NotificacaoOrcamento | None:
        modelo = await self._sessao.get(NotificacaoOrcamentoModel, id_notificacao)
        if modelo is None:
            return None
        return NotificacaoOrcamento(
            id_notificacao=modelo.id_notificacao,
            numero_os=NumeroOS(modelo.numero_os),
            decisao=modelo.decisao,
            status_resultante=modelo.status_resultante,
            recebida_em=modelo.recebida_em,
        )
