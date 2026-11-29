from uuid import UUID

from application.dtos.peca import PecaDTO
from application.events.event_dispatcher import EventDispatcher
from domain.repositories.estoque_repository import EstoqueRepository
from domain.repositories.peca_repository import PecaRepository


class ReporPeca:
    """Entrada de peças no estoque. O aumento de saldo é despachado na mesma transação, para a
    alocação às OS com peça pendente (RF-12, RF-19, RNF-08)."""

    def __init__(
        self,
        pecas: PecaRepository,
        estoques: EstoqueRepository,
        eventos: EventDispatcher,
    ):
        self._pecas = pecas
        self._estoques = estoques
        self._eventos = eventos

    async def executar(self, id: UUID, quantidade: int) -> PecaDTO:
        peca = await self._pecas.buscar_ativa_por_id(id)
        estoque = await self._estoques.buscar_por_peca(peca.id)
        estoque.repor(quantidade)
        await self._estoques.salvar(estoque)
        await self._eventos.despachar(estoque.collect_domain_events())
        return PecaDTO.de_entidades(peca, estoque)
