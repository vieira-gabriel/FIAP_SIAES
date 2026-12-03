from uuid import UUID

from application.use_cases.atualizar_cliente import AtualizarCliente
from application.use_cases.cadastrar_cliente import CadastrarCliente
from application.use_cases.detalhar_cliente import DetalharCliente
from application.use_cases.excluir_cliente import ExcluirCliente
from application.use_cases.listar_clientes import ListarClientes
from domain.value_objects.documento import Documento
from presentation.presenters.cliente import apresentar_cliente, apresentar_clientes
from presentation.schemas.cliente import ClienteRequest, ClienteResponse


async def cadastrar_cliente_controller(
    dados: ClienteRequest,
    caso_de_uso: CadastrarCliente,
) -> ClienteResponse:
    cliente = await caso_de_uso.executar(
        dados.nome, Documento.de_texto(dados.documento), dados.email, dados.telefone
    )
    return apresentar_cliente(cliente)


async def listar_clientes_controller(caso_de_uso: ListarClientes) -> list[ClienteResponse]:
    return apresentar_clientes(await caso_de_uso.executar())


async def detalhar_cliente_controller(
    id: UUID,
    caso_de_uso: DetalharCliente,
) -> ClienteResponse:
    return apresentar_cliente(await caso_de_uso.executar(id))


async def atualizar_cliente_controller(
    id: UUID,
    dados: ClienteRequest,
    caso_de_uso: AtualizarCliente,
) -> ClienteResponse:
    cliente = await caso_de_uso.executar(
        id, dados.nome, Documento.de_texto(dados.documento), dados.email, dados.telefone
    )
    return apresentar_cliente(cliente)


async def excluir_cliente_controller(id: UUID, caso_de_uso: ExcluirCliente) -> None:
    await caso_de_uso.executar(id)
