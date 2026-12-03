from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta

import pytest

from domain.entities.notificacao_orcamento import NotificacaoOrcamento
from domain.exceptions import (
    NotificacaoDivergente,
    NotificacaoOrcamentoInvalida,
    RegraDeNegocioViolada,
    ValorInvalido,
)
from domain.value_objects.decisao_orcamento import DecisaoOrcamento
from domain.value_objects.numero_os import NumeroOS
from domain.value_objects.status_os import StatusOS


def criar_notificacao(**alteracoes) -> NotificacaoOrcamento:
    dados = {
        "id_notificacao": "portal-2026-0001",
        "numero_os": NumeroOS("529-7F3A9C2B"),
        "decisao": DecisaoOrcamento.APROVADO,
        "status_resultante": StatusOS.AGUARDANDO_EXECUCAO,
    }
    dados.update(alteracoes)
    return NotificacaoOrcamento(**dados)


def test_guarda_os_dados_e_o_momento_do_recebimento_em_utc():
    antes = datetime.now(UTC)

    notificacao = criar_notificacao()

    assert notificacao.id_notificacao == "portal-2026-0001"
    assert notificacao.numero_os == NumeroOS("529-7F3A9C2B")
    assert notificacao.decisao is DecisaoOrcamento.APROVADO
    assert notificacao.status_resultante is StatusOS.AGUARDANDO_EXECUCAO
    assert antes <= notificacao.recebida_em <= antes + timedelta(seconds=1)
    assert notificacao.recebida_em.tzinfo is UTC


def test_aceita_identificador_de_100_caracteres():
    assert len(criar_notificacao(id_notificacao="x" * 100).id_notificacao) == 100


@pytest.mark.parametrize(
    "alteracao",
    [
        {"id_notificacao": ""},
        {"id_notificacao": "   "},
        {"id_notificacao": "x" * 101},
        {"id_notificacao": "<script>"},
        {"id_notificacao": None},
        {"numero_os": "529-7F3A9C2B"},
        {"decisao": "APROVADO_PARCIAL"},
        {"status_resultante": "CANCELADA_PELO_PORTAL"},
        {"recebida_em": datetime(2026, 12, 2, 10, 0)},
    ],
    ids=[
        "id vazio",
        "id em branco",
        "id com 101 caracteres",
        "id com marcação",
        "id ausente",
        "número fora do objeto de valor",
        "decisão desconhecida",
        "status desconhecido",
        "momento sem fuso",
    ],
)
def test_notificacao_invalida_responde_valor_invalido(alteracao):
    with pytest.raises(NotificacaoOrcamentoInvalida) as erro:
        criar_notificacao(**alteracao)

    assert isinstance(erro.value, ValorInvalido)


def test_a_notificacao_registrada_nao_muda():
    notificacao = criar_notificacao()

    with pytest.raises(FrozenInstanceError):
        notificacao.decisao = DecisaoOrcamento.RECUSADO


async def test_repositorio_em_memoria_da_fixture_guarda_pelo_identificador(
    notificacoes_orcamento,
):
    notificacao = criar_notificacao()

    await notificacoes_orcamento.salvar(notificacao)

    assert await notificacoes_orcamento.buscar_por_id_notificacao("portal-2026-0001") is notificacao
    assert await notificacoes_orcamento.buscar_por_id_notificacao("outra") is None


def test_reenvio_com_a_mesma_os_e_a_mesma_decisao_e_aceito():
    notificacao = criar_notificacao()

    notificacao.exigir_mesmo_conteudo(NumeroOS("529-7F3A9C2B"), DecisaoOrcamento.APROVADO)


@pytest.mark.parametrize(
    ("numero_os", "decisao"),
    [
        (NumeroOS("111-AAAAAAAA"), DecisaoOrcamento.APROVADO),
        (NumeroOS("529-7F3A9C2B"), DecisaoOrcamento.RECUSADO),
    ],
)
def test_reenvio_com_outra_os_ou_outra_decisao_e_divergente(numero_os, decisao):
    notificacao = criar_notificacao()

    with pytest.raises(NotificacaoDivergente, match="portal-2026-0001") as erro:
        notificacao.exigir_mesmo_conteudo(numero_os, decisao)

    assert isinstance(erro.value, RegraDeNegocioViolada)
