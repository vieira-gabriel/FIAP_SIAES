from dataclasses import dataclass
from uuid import UUID

from domain.entities.veiculo import Veiculo


@dataclass(frozen=True)
class VeiculoDTO:
    """Representação de saída de um veículo (RF-07, RF-08)."""

    id: UUID
    cliente_id: UUID
    placa: str
    marca: str
    modelo: str
    ano: int

    @classmethod
    def de_entidade(cls, veiculo: Veiculo) -> "VeiculoDTO":
        return cls(
            id=veiculo.id,
            cliente_id=veiculo.cliente_id,
            placa=veiculo.placa.valor,
            marca=veiculo.marca,
            modelo=veiculo.modelo,
            ano=veiculo.ano,
        )
