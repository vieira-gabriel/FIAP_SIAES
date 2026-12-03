from application.dtos.notificacao_orcamento import NotificacaoOrcamentoDTO
from application.events.event_dispatcher import EventDispatcher
from domain.entities.notificacao_orcamento import NotificacaoOrcamento
from domain.exceptions import EntidadeNaoEncontrada, ValorInvalido
from domain.repositories.notificacao_orcamento_repository import NotificacaoOrcamentoRepository
from domain.repositories.ordem_servico_repository import OrdemServicoRepository
from domain.value_objects.decisao_orcamento import DecisaoOrcamento
from domain.value_objects.numero_os import NumeroOS


class DecidirOrcamentoPorNotificacao:
    """Um sistema externo informa a aprovação ou a recusa do orçamento pelo webhook (RF-28).

    A OS é bloqueada antes de procurar a notificação: um reenvio simultâneo espera a primeira
    gravar e recebe a resposta original, em vez de tentar a transição de novo. A notificação, a
    decisão e o estorno da recusa (`OSCanceladaEvent`) gravam na mesma transação (RNF-08).
    """

    def __init__(
        self,
        ordens: OrdemServicoRepository,
        notificacoes: NotificacaoOrcamentoRepository,
        eventos: EventDispatcher,
    ):
        self._ordens = ordens
        self._notificacoes = notificacoes
        self._eventos = eventos

    async def executar(
        self, id_notificacao: str, numero: str, decisao: DecisaoOrcamento
    ) -> NotificacaoOrcamentoDTO:
        numero_os = _numero_da_os(numero)
        os = await self._ordens.buscar_por_numero(numero_os)
        if os is None:
            raise EntidadeNaoEncontrada("Ordem de serviço", numero_os.valor)
        recebida = await self._notificacoes.buscar_por_id_notificacao(id_notificacao)
        if recebida is not None:
            recebida.exigir_mesmo_conteudo(numero_os, decisao)
            return NotificacaoOrcamentoDTO.de_entidade(recebida)
        os.decidir_orcamento(decisao)
        notificacao = NotificacaoOrcamento(
            id_notificacao=id_notificacao,
            numero_os=numero_os,
            decisao=decisao,
            status_resultante=os.status,
        )
        await self._ordens.salvar(os)
        await self._notificacoes.salvar(notificacao)
        await self._eventos.despachar(os.collect_domain_events())
        return NotificacaoOrcamentoDTO.de_entidade(notificacao)


def _numero_da_os(numero: str) -> NumeroOS:
    """Número malformado responde como inexistente, com `404` (ADR 0007)."""
    numero_normalizado = numero.strip().upper()
    try:
        return NumeroOS(numero_normalizado)
    except ValorInvalido:
        raise EntidadeNaoEncontrada("Ordem de serviço", numero_normalizado) from None
