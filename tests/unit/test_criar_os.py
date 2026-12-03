from decimal import Decimal
from uuid import uuid4

import pytest
from conftest import PecaRepositoryEmMemoria, ServicoRepositoryEmMemoria

from application.dtos.ordem_servico import OrdemServicoDTO
from application.use_cases import criar_os as modulo
from application.use_cases.criar_os import (
    CriarOS,
    DadosDoNovoCliente,
    DadosDoNovoVeiculo,
    ItemPecaNaAbertura,
)
from domain.entities.cliente import Cliente
from domain.entities.ordem_servico import OrdemServico
from domain.entities.peca import Peca
from domain.entities.servico import Servico
from domain.entities.usuario import Usuario
from domain.entities.veiculo import Veiculo
from domain.exceptions import (
    DocumentoJaCadastrado,
    EntidadeNaoEncontrada,
    ItemIndisponivel,
    ItemJaIncluido,
    NumeroOSIndisponivel,
    OrdemServicoInvalida,
    OSDeOutroCliente,
)
from domain.value_objects.cpf import CPF
from domain.value_objects.numero_os import NumeroOS
from domain.value_objects.perfil_usuario import PerfilUsuario
from domain.value_objects.placa import Placa
from domain.value_objects.valor import Valor

ATENDENTE = Usuario(
    nome="Ana", email="ana@oficina.com", senha_hash="h", perfil=PerfilUsuario.ATENDENTE
)
CPF_MARIA = "529.982.247-25"
NOVO_CLIENTE = DadosDoNovoCliente(nome="Maria", email="m@exemplo.com", telefone="11")
NOVO_VEICULO = DadosDoNovoVeiculo(marca="Fiat", modelo="Uno", ano=2015)


def _caso(clientes, veiculos, ordens, servicos=None, pecas=None):
    return CriarOS(
        clientes,
        veiculos,
        ordens,
        servicos or ServicoRepositoryEmMemoria(),
        pecas or PecaRepositoryEmMemoria(),
    )


async def _cliente_existente(clientes, documento=CPF_MARIA) -> Cliente:
    cliente = Cliente(nome="Maria", documento=CPF(documento), email="m@exemplo.com", telefone="11")
    await clientes.salvar(cliente)
    return cliente


async def test_abre_os_com_cliente_e_veiculo_existentes(clientes, veiculos, ordens):
    cliente = await _cliente_existente(clientes)
    veiculo = Veiculo(
        cliente_id=cliente.id, placa=Placa("ABC1D23"), marca="Fiat", modelo="Uno", ano=2015
    )
    await veiculos.salvar(veiculo)

    os = await _caso(clientes, veiculos, ordens).executar(
        CPF(CPF_MARIA), Placa("abc-1d23"), ATENDENTE.id
    )

    assert os.status == "RECEBIDA"
    assert (os.cliente_id, os.veiculo_id, os.atendente_id) == (cliente.id, veiculo.id, ATENDENTE.id)
    assert OrdemServicoDTO.de_entidade(await ordens.buscar_por_id(os.id)) == os
    assert len(clientes.dados) == 1 and len(veiculos.dados) == 1


async def test_cadastra_cliente_e_veiculo_no_mesmo_fluxo(clientes, veiculos, ordens):
    os = await _caso(clientes, veiculos, ordens).executar(
        CPF(CPF_MARIA),
        Placa("ABC1234"),
        ATENDENTE.id,
        cliente_novo=NOVO_CLIENTE,
        veiculo_novo=NOVO_VEICULO,
    )

    cliente = await clientes.buscar_por_documento(CPF(CPF_MARIA))
    veiculo = await veiculos.buscar_por_placa(Placa("ABC1234"))
    assert os.cliente_id == cliente.id
    assert os.veiculo_id == veiculo.id
    assert veiculo.cliente_id == cliente.id


async def test_cliente_inexistente_sem_dados_responde_404(clientes, veiculos, ordens):
    with pytest.raises(EntidadeNaoEncontrada) as erro:
        await _caso(clientes, veiculos, ordens).executar(
            CPF(CPF_MARIA), Placa("ABC1234"), ATENDENTE.id, veiculo_novo=NOVO_VEICULO
        )

    assert erro.value.entidade == "Cliente"
    assert ordens.dados == {}


async def test_veiculo_inexistente_sem_dados_responde_404(clientes, veiculos, ordens):
    await _cliente_existente(clientes)

    with pytest.raises(EntidadeNaoEncontrada) as erro:
        await _caso(clientes, veiculos, ordens).executar(
            CPF(CPF_MARIA), Placa("ABC1234"), ATENDENTE.id
        )

    assert erro.value.entidade == "Veículo"


async def test_placa_de_veiculo_de_outro_cliente_e_recusada(clientes, veiculos, ordens):
    dona = await _cliente_existente(clientes, "111.444.777-35")
    await veiculos.salvar(
        Veiculo(cliente_id=dona.id, placa=Placa("ABC1234"), marca="Fiat", modelo="Uno", ano=2015)
    )
    await _cliente_existente(clientes)

    with pytest.raises(OSDeOutroCliente):
        await _caso(clientes, veiculos, ordens).executar(
            CPF(CPF_MARIA), Placa("ABC1234"), ATENDENTE.id
        )

    assert ordens.dados == {}


async def test_documento_de_cliente_excluido_nao_e_recadastrado_na_abertura(
    clientes, veiculos, ordens
):
    excluido = await _cliente_existente(clientes)
    excluido.excluir()

    with pytest.raises(DocumentoJaCadastrado):
        await _caso(clientes, veiculos, ordens).executar(
            CPF(CPF_MARIA),
            Placa("ABC1234"),
            ATENDENTE.id,
            cliente_novo=NOVO_CLIENTE,
            veiculo_novo=NOVO_VEICULO,
        )


async def test_colisao_de_numero_gera_novo_uuid(clientes, veiculos, ordens, monkeypatch):
    cliente = await _cliente_existente(clientes)
    await veiculos.salvar(
        Veiculo(cliente_id=cliente.id, placa=Placa("ABC1234"), marca="F", modelo="U", ano=2015)
    )
    primeiro, segundo = uuid4(), uuid4()
    sorteios = iter([primeiro, segundo])
    monkeypatch.setattr(modulo, "uuid4", lambda: next(sorteios))
    colidido = OrdemServico.abrir(
        numero=NumeroOS.gerar(CPF(CPF_MARIA), primeiro),
        cliente_id=cliente.id,
        veiculo_id=uuid4(),
        atendente_id=ATENDENTE.id,
    )
    await ordens.salvar(colidido)

    os = await _caso(clientes, veiculos, ordens).executar(
        CPF(CPF_MARIA), Placa("ABC1234"), ATENDENTE.id
    )

    assert os.id == segundo
    assert os.numero == NumeroOS.gerar(CPF(CPF_MARIA), segundo).valor


async def test_sem_numero_livre_apos_as_tentativas_responde_erro(
    clientes, veiculos, ordens, monkeypatch
):
    cliente = await _cliente_existente(clientes)
    await veiculos.salvar(
        Veiculo(cliente_id=cliente.id, placa=Placa("ABC1234"), marca="F", modelo="U", ano=2015)
    )

    async def sempre_ocupado(numero):
        return object()

    monkeypatch.setattr(ordens, "buscar_por_numero", sempre_ocupado)

    with pytest.raises(NumeroOSIndisponivel):
        await _caso(clientes, veiculos, ordens).executar(
            CPF(CPF_MARIA), Placa("ABC1234"), ATENDENTE.id
        )


def _servico(codigo: str = "SRV-1", ativo: bool = True) -> Servico:
    s = Servico(
        codigo=codigo,
        nome="Troca de óleo",
        descricao="Troca de óleo",
        valor_base=Valor(Decimal("120.00")),
        tempo_estimado_minutos=45,
    )
    if not ativo:
        s.excluir()
    return s


def _peca(codigo: str = "PEC-1", ativo: bool = True) -> Peca:
    p = Peca(
        codigo_referencia=codigo,
        nome="Filtro",
        preco_unitario=Valor(Decimal("35.90")),
        prazo_reposicao_dias=3,
    )
    if not ativo:
        p.excluir()
    return p


async def test_abre_os_com_servicos_e_pecas(clientes, veiculos, ordens, servicos, pecas):
    servico = _servico()
    peca = _peca()
    await servicos.salvar(servico)
    await pecas.salvar(peca)

    os = await _caso(clientes, veiculos, ordens, servicos, pecas).executar(
        CPF(CPF_MARIA),
        Placa("ABC1234"),
        ATENDENTE.id,
        cliente_novo=NOVO_CLIENTE,
        veiculo_novo=NOVO_VEICULO,
        servicos_ids=[servico.id],
        pecas_solicitadas=[ItemPecaNaAbertura(peca.id, 2)],
    )

    assert os.status == "RECEBIDA"
    assert len(os.servicos) == 1
    assert os.servicos[0].servico_id == servico.id
    assert os.servicos[0].preco_congelado == Decimal("120.00")
    assert len(os.pecas) == 1
    assert os.pecas[0].peca_id == peca.id
    assert os.pecas[0].quantidade == 2
    assert os.pecas[0].quantidade_reservada == 0
    assert os.pecas[0].quantidade_pendente == 0
    salva = await ordens.buscar_por_id(os.id)
    assert salva.orcamento is None
    assert OrdemServicoDTO.de_entidade(salva) == os


async def test_abertura_com_servico_inexistente_recusa(clientes, veiculos, ordens, servicos, pecas):
    with pytest.raises(EntidadeNaoEncontrada) as erro:
        await _caso(clientes, veiculos, ordens, servicos, pecas).executar(
            CPF(CPF_MARIA),
            Placa("ABC1234"),
            ATENDENTE.id,
            cliente_novo=NOVO_CLIENTE,
            veiculo_novo=NOVO_VEICULO,
            servicos_ids=[uuid4()],
        )

    assert erro.value.entidade == "Serviço"
    assert ordens.dados == {}


async def test_abertura_com_peca_inexistente_recusa(clientes, veiculos, ordens, servicos, pecas):
    with pytest.raises(EntidadeNaoEncontrada) as erro:
        await _caso(clientes, veiculos, ordens, servicos, pecas).executar(
            CPF(CPF_MARIA),
            Placa("ABC1234"),
            ATENDENTE.id,
            cliente_novo=NOVO_CLIENTE,
            veiculo_novo=NOVO_VEICULO,
            pecas_solicitadas=[ItemPecaNaAbertura(uuid4(), 1)],
        )

    assert erro.value.entidade == "Peça"
    assert ordens.dados == {}


async def test_abertura_com_item_inativo_recusa(clientes, veiculos, ordens, servicos, pecas):
    servico = _servico(ativo=False)
    await servicos.salvar(servico)

    with pytest.raises(ItemIndisponivel):
        await _caso(clientes, veiculos, ordens, servicos, pecas).executar(
            CPF(CPF_MARIA),
            Placa("ABC1234"),
            ATENDENTE.id,
            cliente_novo=NOVO_CLIENTE,
            veiculo_novo=NOVO_VEICULO,
            servicos_ids=[servico.id],
        )

    assert ordens.dados == {}


async def test_abertura_com_item_duplicado_recusa(clientes, veiculos, ordens, servicos, pecas):
    peca = _peca()
    await pecas.salvar(peca)

    with pytest.raises(ItemJaIncluido):
        await _caso(clientes, veiculos, ordens, servicos, pecas).executar(
            CPF(CPF_MARIA),
            Placa("ABC1234"),
            ATENDENTE.id,
            cliente_novo=NOVO_CLIENTE,
            veiculo_novo=NOVO_VEICULO,
            pecas_solicitadas=[
                ItemPecaNaAbertura(peca.id, 1),
                ItemPecaNaAbertura(peca.id, 2),
            ],
        )

    assert ordens.dados == {}


async def test_abertura_com_quantidade_nao_positiva_recusa(
    clientes, veiculos, ordens, servicos, pecas
):
    peca = _peca()
    await pecas.salvar(peca)

    with pytest.raises(OrdemServicoInvalida):
        await _caso(clientes, veiculos, ordens, servicos, pecas).executar(
            CPF(CPF_MARIA),
            Placa("ABC1234"),
            ATENDENTE.id,
            cliente_novo=NOVO_CLIENTE,
            veiculo_novo=NOVO_VEICULO,
            pecas_solicitadas=[ItemPecaNaAbertura(peca.id, 0)],
        )

    assert ordens.dados == {}
