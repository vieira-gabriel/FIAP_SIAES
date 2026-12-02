from application.dtos.veiculo import VeiculoDTO
from presentation.schemas.veiculo import VeiculoResponse


def apresentar_veiculo(veiculo: VeiculoDTO) -> VeiculoResponse:
    return VeiculoResponse(
        id=veiculo.id,
        cliente_id=veiculo.cliente_id,
        placa=veiculo.placa,
        marca=veiculo.marca,
        modelo=veiculo.modelo,
        ano=veiculo.ano,
    )


def apresentar_veiculos(veiculos: list[VeiculoDTO]) -> list[VeiculoResponse]:
    return [apresentar_veiculo(veiculo) for veiculo in veiculos]
