from uuid import UUID

from application.use_cases.atualizar_veiculo import AtualizarVeiculo
from application.use_cases.cadastrar_veiculo import CadastrarVeiculo
from application.use_cases.detalhar_veiculo import DetalharVeiculo
from application.use_cases.excluir_veiculo import ExcluirVeiculo
from application.use_cases.listar_veiculos import ListarVeiculos
from domain.value_objects.placa import Placa
from presentation.presenters.veiculo import apresentar_veiculo, apresentar_veiculos
from presentation.schemas.veiculo import (
    AtualizarVeiculoRequest,
    CadastrarVeiculoRequest,
    VeiculoResponse,
)


async def cadastrar_veiculo_controller(
    dados: CadastrarVeiculoRequest,
    caso_de_uso: CadastrarVeiculo,
) -> VeiculoResponse:
    veiculo = await caso_de_uso.executar(
        dados.cliente_id, Placa(dados.placa), dados.marca, dados.modelo, dados.ano
    )
    return apresentar_veiculo(veiculo)


async def listar_veiculos_controller(
    cliente_id: UUID | None,
    caso_de_uso: ListarVeiculos,
) -> list[VeiculoResponse]:
    return apresentar_veiculos(await caso_de_uso.executar(cliente_id))


async def detalhar_veiculo_controller(
    id: UUID,
    caso_de_uso: DetalharVeiculo,
) -> VeiculoResponse:
    return apresentar_veiculo(await caso_de_uso.executar(id))


async def atualizar_veiculo_controller(
    id: UUID,
    dados: AtualizarVeiculoRequest,
    caso_de_uso: AtualizarVeiculo,
) -> VeiculoResponse:
    veiculo = await caso_de_uso.executar(
        id, Placa(dados.placa), dados.marca, dados.modelo, dados.ano
    )
    return apresentar_veiculo(veiculo)


async def excluir_veiculo_controller(id: UUID, caso_de_uso: ExcluirVeiculo) -> None:
    await caso_de_uso.executar(id)
