"""Adaptador das notificações de decisão do orçamento com PostgreSQL real (RF-28, ADR 0007)."""

import pytest
from sqlalchemy.exc import IntegrityError

from domain.entities.cliente import Cliente
from domain.entities.notificacao_orcamento import NotificacaoOrcamento
from domain.entities.ordem_servico import OrdemServico
from domain.entities.usuario import Usuario
from domain.entities.veiculo import Veiculo
from domain.value_objects.cpf import CPF
from domain.value_objects.decisao_orcamento import DecisaoOrcamento
from domain.value_objects.numero_os import NumeroOS
from domain.value_objects.perfil_usuario import PerfilUsuario
from domain.value_objects.placa import Placa
from domain.value_objects.status_os import StatusOS
from infrastructure.database.unidade_de_trabalho import UnidadeDeTrabalhoSqlAlchemy
from infrastructure.repositories.postgres_cliente_repository import PostgresClienteRepository
from infrastructure.repositories.postgres_notificacao_orcamento_repository import (
    PostgresNotificacaoOrcamentoRepository,
)
from infrastructure.repositories.postgres_ordem_servico_repository import (
    PostgresOrdemServicoRepository,
)
from infrastructure.repositories.postgres_usuario_repository import PostgresUsuarioRepository
from infrastructure.repositories.postgres_veiculo_repository import PostgresVeiculoRepository

NUMERO_OS = NumeroOS("529-7F3A9C2B")


@pytest.fixture
async def os_gravada(fabrica_de_sessoes) -> OrdemServico:
    """A notificação aponta para o número de uma OS existente (chave estrangeira, RNF-09)."""
    atendente = Usuario(
        nome="Ana", email="ana@oficina.com", senha_hash="h", perfil=PerfilUsuario.ATENDENTE
    )
    cliente = Cliente(
        nome="Carla",
        documento=CPF("529.982.247-25"),
        email="carla@email.com",
        telefone="11999990000",
    )
    veiculo = Veiculo(
        cliente_id=cliente.id, placa=Placa("ABC1D23"), marca="Fiat", modelo="Uno", ano=2020
    )
    os = OrdemServico.abrir(
        numero=NUMERO_OS,
        cliente_id=cliente.id,
        veiculo_id=veiculo.id,
        atendente_id=atendente.id,
    )
    async with UnidadeDeTrabalhoSqlAlchemy(fabrica_de_sessoes) as unidade:
        sessao = unidade.sessao
        await PostgresUsuarioRepository(sessao).salvar(atendente)
        await PostgresClienteRepository(sessao).salvar(cliente)
        await sessao.flush()
        await PostgresVeiculoRepository(sessao).salvar(veiculo)
        await sessao.flush()
        await PostgresOrdemServicoRepository(sessao).salvar(os)
    return os


def _notificacao(id_notificacao: str = "notif-1", numero: NumeroOS = NUMERO_OS):
    return NotificacaoOrcamento(
        id_notificacao=id_notificacao,
        numero_os=numero,
        decisao=DecisaoOrcamento.RECUSADO,
        status_resultante=StatusOS.CANCELADA,
    )


async def _salvar(fabrica_de_sessoes, notificacao: NotificacaoOrcamento) -> None:
    async with UnidadeDeTrabalhoSqlAlchemy(fabrica_de_sessoes) as unidade:
        await PostgresNotificacaoOrcamentoRepository(unidade.sessao).salvar(notificacao)


async def _buscar(fabrica_de_sessoes, id_notificacao: str) -> NotificacaoOrcamento | None:
    async with UnidadeDeTrabalhoSqlAlchemy(fabrica_de_sessoes) as unidade:
        repositorio = PostgresNotificacaoOrcamentoRepository(unidade.sessao)
        return await repositorio.buscar_por_id_notificacao(id_notificacao)


async def test_notificacao_gravada_e_lida_pelo_identificador(fabrica_de_sessoes, os_gravada):
    notificacao = _notificacao()

    await _salvar(fabrica_de_sessoes, notificacao)

    assert await _buscar(fabrica_de_sessoes, "notif-1") == notificacao


async def test_identificador_desconhecido_devolve_none(fabrica_de_sessoes, os_gravada):
    assert await _buscar(fabrica_de_sessoes, "nunca-recebida") is None


async def test_o_mesmo_identificador_nao_e_gravado_duas_vezes(fabrica_de_sessoes, os_gravada):
    await _salvar(fabrica_de_sessoes, _notificacao())

    with pytest.raises(IntegrityError):
        await _salvar(fabrica_de_sessoes, _notificacao())


async def test_numero_de_os_inexistente_e_recusado_pelo_banco(fabrica_de_sessoes, os_gravada):
    with pytest.raises(IntegrityError):
        await _salvar(fabrica_de_sessoes, _notificacao(numero=NumeroOS("111-AAAAAAAA")))
