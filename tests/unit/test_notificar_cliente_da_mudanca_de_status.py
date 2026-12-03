import logging
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from application.ports.notificador_de_status import NotificadorDeStatus
from application.use_cases.notificar_cliente_da_mudanca_de_status import (
    NotificarClienteDaMudancaDeStatus,
)
from domain.entities.cliente import Cliente
from domain.entities.ordem_servico import OrdemServico
from domain.entities.servico import Servico
from domain.entities.usuario import Usuario
from domain.events.status_os_alterado_event import StatusOSAlteradoEvent
from domain.value_objects.cpf import CPF
from domain.value_objects.numero_os import NumeroOS
from domain.value_objects.perfil_usuario import PerfilUsuario
from domain.value_objects.status_os import StatusOS
from domain.value_objects.valor import Valor

MOMENTO = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)
NUMERO = "529-7F3A9C2B"
DOCUMENTO = "52998224725"
EMAIL = "maria@cliente.com"
URL_PUBLICA = "https://siaes.exemplo.com"
LINK = f"{URL_PUBLICA}/cliente/#numero={NUMERO}"
GERENTE = Usuario(
    nome="Gerente", email="gerente@oficina.com", senha_hash="hash", perfil=PerfilUsuario.GERENTE
)


class NotificadorFalso(NotificadorDeStatus):
    def __init__(self, erro: Exception | None = None):
        self.enviados: list[dict[str, str]] = []
        self._erro = erro

    async def enviar(self, *, destinatario, assunto, corpo):
        if self._erro:
            raise self._erro
        self.enviados.append({"destinatario": destinatario, "assunto": assunto, "corpo": corpo})


@pytest.fixture
def notificador() -> NotificadorFalso:
    return NotificadorFalso()


@pytest.fixture
async def cliente(clientes) -> Cliente:
    cliente = Cliente(nome="Maria", documento=CPF(DOCUMENTO), email=EMAIL, telefone="11999999999")
    await clientes.salvar(cliente)
    return cliente


async def _os(ordens, cliente: Cliente, status: StatusOS) -> OrdemServico:
    os = OrdemServico(
        numero=NumeroOS(NUMERO),
        cliente_id=cliente.id,
        veiculo_id=uuid4(),
        atendente_id=uuid4(),
        mecanico_id=GERENTE.id,
        status=status,
    )
    await ordens.salvar(os)
    return os


def _servico(valor: str) -> Servico:
    return Servico(
        codigo="SRV-001",
        nome="Revisão completa",
        descricao="Revisão",
        valor_base=Valor(valor),
        tempo_estimado_minutos=120,
    )


async def _notificar(ordens, clientes, notificador, os: OrdemServico) -> None:
    [evento] = os.collect_eventos_de_notificacao()
    caso_de_uso = NotificarClienteDaMudancaDeStatus(ordens, clientes, notificador, URL_PUBLICA)
    await caso_de_uso.executar(evento, MOMENTO)


async def test_orcamento_traz_o_valor_total_e_o_pedido_de_aprovacao(
    ordens, clientes, notificador, cliente
):
    os = await _os(ordens, cliente, StatusOS.EM_DIAGNOSTICO)
    servico = _servico("1234.50")
    os.incluir_servico(servico)
    os.finalizar_orcamento(GERENTE.id, [servico], [])

    await _notificar(ordens, clientes, notificador, os)

    [email] = notificador.enviados
    assert email["destinatario"] == EMAIL
    assert email["assunto"] == f"SIAES - OS {NUMERO}: Orçamento aguardando aprovação"
    assert "Valor total do orçamento: R$ 1.234,50." in email["corpo"]
    assert "Aprove ou recuse" in email["corpo"]


async def test_inicio_da_execucao_traz_a_estimativa_de_entrega(
    ordens, clientes, notificador, cliente
):
    os = await _os(ordens, cliente, StatusOS.AGUARDANDO_EXECUCAO)
    os.iniciar_execucao(GERENTE)

    await _notificar(ordens, clientes, notificador, os)

    [email] = notificador.enviados
    assert email["assunto"] == f"SIAES - OS {NUMERO}: Serviço em execução"
    assert f"Estimativa de entrega: {os.estimar_entrega(MOMENTO):%d/%m/%Y}." in email["corpo"]


async def test_inicio_sem_estimativa_quando_a_os_ja_foi_cancelada_antes_do_envio(
    ordens, clientes, notificador, cliente
):
    os = await _os(ordens, cliente, StatusOS.AGUARDANDO_EXECUCAO)
    os.iniciar_execucao(GERENTE)
    [inicio] = os.collect_eventos_de_notificacao()
    os.cancelar(GERENTE.id, "Peça com defeito")
    caso_de_uso = NotificarClienteDaMudancaDeStatus(ordens, clientes, notificador, URL_PUBLICA)

    await caso_de_uso.executar(inicio, MOMENTO)

    [email] = notificador.enviados
    assert "O serviço começou." in email["corpo"]
    assert "Estimativa" not in email["corpo"]


async def test_finalizacao_avisa_que_o_veiculo_esta_pronto(ordens, clientes, notificador, cliente):
    os = await _os(ordens, cliente, StatusOS.EM_EXECUCAO)
    os.concluir_manutencao(GERENTE)

    await _notificar(ordens, clientes, notificador, os)

    [email] = notificador.enviados
    assert email["assunto"] == f"SIAES - OS {NUMERO}: Veículo pronto para retirada"
    assert "pronto para retirada" in email["corpo"]


async def test_cancelamento_pelo_gerente_traz_o_motivo(ordens, clientes, notificador, cliente):
    os = await _os(ordens, cliente, StatusOS.RECEBIDA)
    os.cancelar(GERENTE.id, "Cliente desistiu do serviço")

    await _notificar(ordens, clientes, notificador, os)

    [email] = notificador.enviados
    assert email["assunto"] == f"SIAES - OS {NUMERO}: Ordem de serviço cancelada"
    assert "Motivo: Cliente desistiu do serviço" in email["corpo"]


async def test_rejeicao_do_orcamento_informa_a_recusa(ordens, clientes, notificador, cliente):
    os = await _os(ordens, cliente, StatusOS.AGUARDANDO_APROVACAO)
    os.rejeitar_orcamento()

    await _notificar(ordens, clientes, notificador, os)

    [email] = notificador.enviados
    assert "O orçamento foi recusado." in email["corpo"]


async def test_corpo_traz_o_link_com_o_numero_e_nunca_o_documento(
    ordens, clientes, notificador, cliente
):
    os = await _os(ordens, cliente, StatusOS.EM_EXECUCAO)
    os.concluir_manutencao(GERENTE)
    caso_de_uso = NotificarClienteDaMudancaDeStatus(
        ordens, clientes, notificador, URL_PUBLICA + "/"
    )

    await caso_de_uso.executar(os.collect_eventos_de_notificacao()[0], MOMENTO)

    [email] = notificador.enviados
    assert LINK in email["corpo"]
    assert DOCUMENTO not in email["corpo"]
    assert "529.982.247-25" not in email["corpo"]


async def test_falha_do_envio_vai_ao_log_com_o_numero_e_o_status_sem_o_email(
    ordens, clientes, cliente, caplog
):
    os = await _os(ordens, cliente, StatusOS.EM_EXECUCAO)
    os.concluir_manutencao(GERENTE)
    notificador = NotificadorFalso(ConnectionRefusedError(f"recusado para {EMAIL}"))

    with caplog.at_level(logging.ERROR):
        await _notificar(ordens, clientes, notificador, os)

    [registro] = caplog.records
    assert NUMERO in registro.getMessage()
    assert "FINALIZADA" in registro.getMessage()
    assert EMAIL not in caplog.text


async def test_os_inexistente_nao_envia_e_vai_ao_log(ordens, clientes, notificador, caplog):
    evento = StatusOSAlteradoEvent(
        os_id=uuid4(),
        numero=NumeroOS(NUMERO),
        status_anterior=StatusOS.EM_EXECUCAO,
        status_novo=StatusOS.FINALIZADA,
    )
    caso_de_uso = NotificarClienteDaMudancaDeStatus(ordens, clientes, notificador, URL_PUBLICA)

    with caplog.at_level(logging.ERROR):
        await caso_de_uso.executar(evento, MOMENTO)

    assert notificador.enviados == []
    assert NUMERO in caplog.text


async def test_cliente_inexistente_nao_envia(ordens, clientes, notificador, caplog):
    cliente_sem_cadastro = Cliente(
        nome="Maria", documento=CPF(DOCUMENTO), email=EMAIL, telefone="11999999999"
    )
    os = await _os(ordens, cliente_sem_cadastro, StatusOS.EM_EXECUCAO)
    os.concluir_manutencao(GERENTE)

    with caplog.at_level(logging.ERROR):
        await _notificar(ordens, clientes, notificador, os)

    assert notificador.enviados == []
    assert NUMERO in caplog.text
