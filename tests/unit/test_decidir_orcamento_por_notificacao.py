from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest

from application.events.event_dispatcher import EventDispatcher
from application.handlers.estorno_reservas_handler import EstornoReservasHandler
from application.use_cases.decidir_orcamento_por_notificacao import (
    DecidirOrcamentoPorNotificacao,
)
from domain.entities.estoque_peca import EstoquePeca
from domain.entities.item_peca import ItemPeca
from domain.entities.ordem_servico import OrdemServico
from domain.events.os_cancelada_event import OSCanceladaEvent
from domain.exceptions import (
    EntidadeNaoEncontrada,
    NotificacaoDivergente,
    TransicaoDeStatusInvalida,
)
from domain.value_objects.decisao_orcamento import DecisaoOrcamento
from domain.value_objects.numero_os import NumeroOS
from domain.value_objects.origem_transicao import OrigemTransicao
from domain.value_objects.status_os import StatusOS
from domain.value_objects.valor import Valor

NUMERO = "529-7F3A9C2B"
ID_NOTIFICACAO = "pagamento-9f2c"


@pytest.fixture
def decidir(ordens, notificacoes_orcamento, estoques) -> DecidirOrcamentoPorNotificacao:
    despachador = EventDispatcher()
    despachador.registrar(OSCanceladaEvent, EstornoReservasHandler(estoques))
    return DecidirOrcamentoPorNotificacao(ordens, notificacoes_orcamento, despachador)


def _peca_reservada(peca_id: UUID, quantidade: int) -> ItemPeca:
    return ItemPeca(
        peca_id=peca_id,
        nome="Filtro de óleo",
        quantidade=quantidade,
        preco_unitario_congelado=Valor("35.90"),
        prazo_reposicao_dias=3,
        quantidade_reservada=quantidade,
        quantidade_pendente=0,
    )


async def _os(ordens, status=StatusOS.AGUARDANDO_APROVACAO, numero=NUMERO, pecas=()):
    os = OrdemServico(
        numero=NumeroOS(numero),
        cliente_id=uuid4(),
        veiculo_id=uuid4(),
        atendente_id=uuid4(),
        status=status,
        data_abertura=datetime(2026, 10, 27, 9, 0, tzinfo=UTC),
        pecas=list(pecas),
    )
    await ordens.salvar(os)
    return os


async def test_aprovado_leva_a_os_a_aguardando_execucao_com_origem_cliente(decidir, ordens):
    os = await _os(ordens)

    resposta = await decidir.executar(ID_NOTIFICACAO, NUMERO, DecisaoOrcamento.APROVADO)

    assert (resposta.numero_os, resposta.status, resposta.id_notificacao) == (
        NUMERO,
        StatusOS.AGUARDANDO_EXECUCAO,
        ID_NOTIFICACAO,
    )
    registro = os.historico[-1]
    assert (registro.status_novo, registro.origem, registro.usuario_id) == (
        StatusOS.AGUARDANDO_EXECUCAO,
        OrigemTransicao.CLIENTE,
        None,
    )


async def test_recusado_cancela_a_os_e_devolve_as_reservas(decidir, ordens, estoques):
    peca_id = uuid4()
    estoque = EstoquePeca(peca_id=peca_id, quantidade_fisica=5, quantidade_reservada=2)
    await estoques.salvar(estoque)
    os = await _os(ordens, pecas=[_peca_reservada(peca_id, 2)])

    resposta = await decidir.executar(ID_NOTIFICACAO, NUMERO, DecisaoOrcamento.RECUSADO)

    assert resposta.status is StatusOS.CANCELADA
    assert os.status is StatusOS.CANCELADA
    assert (estoque.quantidade_reservada, estoque.saldo_disponivel()) == (0, 5)


async def test_registra_a_notificacao_com_o_status_resultante(
    decidir, ordens, notificacoes_orcamento
):
    await _os(ordens)

    resposta = await decidir.executar(ID_NOTIFICACAO, NUMERO, DecisaoOrcamento.APROVADO)

    registrada = await notificacoes_orcamento.buscar_por_id_notificacao(ID_NOTIFICACAO)
    assert (registrada.numero_os, registrada.decisao, registrada.status_resultante) == (
        NumeroOS(NUMERO),
        DecisaoOrcamento.APROVADO,
        StatusOS.AGUARDANDO_EXECUCAO,
    )
    assert resposta.processada_em == registrada.recebida_em


async def test_reenvio_identico_devolve_a_resposta_original_sem_nova_transicao(decidir, ordens):
    os = await _os(ordens)
    original = await decidir.executar(ID_NOTIFICACAO, NUMERO, DecisaoOrcamento.APROVADO)
    tamanho_do_historico = len(os.historico)

    reenvio = await decidir.executar(ID_NOTIFICACAO, NUMERO, DecisaoOrcamento.APROVADO)

    assert reenvio == original
    assert len(os.historico) == tamanho_do_historico


async def test_mesmo_id_com_outra_decisao_e_divergente(decidir, ordens):
    await _os(ordens)
    await decidir.executar(ID_NOTIFICACAO, NUMERO, DecisaoOrcamento.APROVADO)

    with pytest.raises(NotificacaoDivergente):
        await decidir.executar(ID_NOTIFICACAO, NUMERO, DecisaoOrcamento.RECUSADO)


async def test_mesmo_id_com_outra_os_e_divergente_e_nao_altera_a_outra_os(decidir, ordens):
    await _os(ordens)
    outra = await _os(ordens, numero="111-AAAAAAAA")
    await decidir.executar(ID_NOTIFICACAO, NUMERO, DecisaoOrcamento.APROVADO)

    with pytest.raises(NotificacaoDivergente):
        await decidir.executar(ID_NOTIFICACAO, "111-AAAAAAAA", DecisaoOrcamento.APROVADO)

    assert outra.status is StatusOS.AGUARDANDO_APROVACAO


async def test_aceita_o_numero_em_minusculas_e_com_espacos(decidir, ordens):
    await _os(ordens)

    resposta = await decidir.executar(ID_NOTIFICACAO, " 529-7f3a9c2b ", DecisaoOrcamento.APROVADO)

    assert resposta.numero_os == NUMERO


@pytest.mark.parametrize("numero", ["111-AAAAAAAA", "numero-malformado"])
async def test_numero_inexistente_ou_malformado_nao_e_encontrado(decidir, numero):
    with pytest.raises(EntidadeNaoEncontrada):
        await decidir.executar(ID_NOTIFICACAO, numero, DecisaoOrcamento.APROVADO)


async def test_os_fora_de_aguardando_aprovacao_recusa_e_nao_registra(
    decidir, ordens, notificacoes_orcamento
):
    await _os(ordens, status=StatusOS.EM_DIAGNOSTICO)

    with pytest.raises(TransicaoDeStatusInvalida):
        await decidir.executar(ID_NOTIFICACAO, NUMERO, DecisaoOrcamento.APROVADO)

    assert await notificacoes_orcamento.buscar_por_id_notificacao(ID_NOTIFICACAO) is None
