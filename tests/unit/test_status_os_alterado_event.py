from collections.abc import Callable
from uuid import uuid4

import pytest

from domain.entities.ordem_servico import OrdemServico
from domain.entities.peca import Peca
from domain.entities.usuario import Usuario
from domain.events.status_os_alterado_event import StatusOSAlteradoEvent
from domain.value_objects.numero_os import NumeroOS
from domain.value_objects.perfil_usuario import PerfilUsuario
from domain.value_objects.status_os import StatusOS
from domain.value_objects.valor import Valor

GERENTE = Usuario(
    nome="Gerente", email="gerente@oficina.com", senha_hash="hash", perfil=PerfilUsuario.GERENTE
)
MECANICO = Usuario(
    nome="Mecânico", email="mecanico@oficina.com", senha_hash="hash", perfil=PerfilUsuario.MECANICO
)
STATUS_NOTIFICADOS = {
    StatusOS.AGUARDANDO_APROVACAO,
    StatusOS.EM_EXECUCAO,
    StatusOS.FINALIZADA,
    StatusOS.CANCELADA,
}


def criar_os(status: StatusOS) -> OrdemServico:
    return OrdemServico(
        numero=NumeroOS("529-7F3A9C2B"),
        cliente_id=uuid4(),
        veiculo_id=uuid4(),
        atendente_id=uuid4(),
        status=status,
    )


def os_aguardando_aprovacao_com_peca_pendente() -> OrdemServico:
    peca = Peca(
        codigo_referencia="FO-1234",
        nome="Filtro de óleo",
        preco_unitario=Valor("35.90"),
        prazo_reposicao_dias=3,
    )
    os = criar_os(StatusOS.EM_DIAGNOSTICO)
    os.incluir_peca(peca, quantidade=1)
    os.finalizar_orcamento(GERENTE.id, [], [peca])
    os.collect_eventos_de_notificacao()
    return os


TRANSICOES: list[tuple[str, Callable[[], OrdemServico], Callable[[OrdemServico], None]]] = [
    (
        "atribuição do mecânico",
        lambda: criar_os(StatusOS.RECEBIDA),
        lambda os: os.atribuir_mecanico(MECANICO, GERENTE),
    ),
    (
        "conclusão do orçamento",
        lambda: criar_os(StatusOS.EM_DIAGNOSTICO),
        lambda os: os.finalizar_orcamento(GERENTE.id, [], []),
    ),
    (
        "aprovação sem peça pendente",
        lambda: criar_os(StatusOS.AGUARDANDO_APROVACAO),
        lambda os: os.aprovar_orcamento(),
    ),
    (
        "aprovação com peça pendente",
        os_aguardando_aprovacao_com_peca_pendente,
        lambda os: os.aprovar_orcamento(),
    ),
    (
        "rejeição do orçamento",
        lambda: criar_os(StatusOS.AGUARDANDO_APROVACAO),
        lambda os: os.rejeitar_orcamento(),
    ),
    (
        "liberação para a execução",
        lambda: criar_os(StatusOS.AGUARDANDO_PECA),
        lambda os: os.liberar_para_execucao(),
    ),
    (
        "início da execução",
        lambda: criar_os(StatusOS.AGUARDANDO_EXECUCAO),
        lambda os: os.iniciar_execucao(GERENTE),
    ),
    (
        "conclusão da manutenção",
        lambda: criar_os(StatusOS.EM_EXECUCAO),
        lambda os: os.concluir_manutencao(GERENTE),
    ),
    (
        "entrega do veículo",
        lambda: criar_os(StatusOS.FINALIZADA),
        lambda os: os.entregar_veiculo(GERENTE.id),
    ),
    *[
        (
            f"cancelamento em {status.value}",
            lambda status=status: criar_os(status),
            lambda os: os.cancelar(GERENTE.id, "Cliente desistiu do serviço"),
        )
        for status in StatusOS
        if status not in {StatusOS.FINALIZADA, StatusOS.ENTREGUE, StatusOS.CANCELADA}
    ],
]


@pytest.mark.parametrize(
    ("preparar", "transitar"),
    [(preparar, transitar) for _, preparar, transitar in TRANSICOES],
    ids=[nome for nome, _, _ in TRANSICOES],
)
def test_so_os_status_de_destino_notificados_acumulam_o_evento(preparar, transitar):
    os = preparar()
    status_anterior = os.status

    transitar(os)

    esperados = (
        [(os.id, os.numero, status_anterior, os.status, os.historico[-1].data_hora)]
        if os.status in STATUS_NOTIFICADOS
        else []
    )
    assert [_dados(evento) for evento in os.collect_eventos_de_notificacao()] == esperados


def test_cada_transicao_notificada_gera_um_evento_na_ordem():
    os = criar_os(StatusOS.EM_DIAGNOSTICO)

    os.finalizar_orcamento(GERENTE.id, [], [])
    os.aprovar_orcamento()
    os.iniciar_execucao(GERENTE)
    os.concluir_manutencao(GERENTE)
    os.entregar_veiculo(GERENTE.id)

    assert [evento.status_novo for evento in os.collect_eventos_de_notificacao()] == [
        StatusOS.AGUARDANDO_APROVACAO,
        StatusOS.EM_EXECUCAO,
        StatusOS.FINALIZADA,
    ]


def test_o_evento_nao_vai_para_os_eventos_do_dispatcher():
    os = criar_os(StatusOS.EM_EXECUCAO)

    os.concluir_manutencao(GERENTE)

    assert not any(
        isinstance(evento, StatusOSAlteradoEvent) for evento in os.collect_domain_events()
    )
    assert len(os.collect_eventos_de_notificacao()) == 1


def test_coletar_esvazia_os_eventos_de_notificacao():
    os = criar_os(StatusOS.EM_EXECUCAO)
    os.concluir_manutencao(GERENTE)

    os.collect_eventos_de_notificacao()

    assert os.collect_eventos_de_notificacao() == []


def _dados(evento: StatusOSAlteradoEvent) -> tuple:
    return (
        evento.os_id,
        evento.numero,
        evento.status_anterior,
        evento.status_novo,
        evento.occurred_on,
    )
