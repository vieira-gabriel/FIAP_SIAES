from uuid import UUID

from application.dtos.veiculo import VeiculoDTO
from domain.repositories.veiculo_repository import VeiculoRepository


class DetalharVeiculo:
    """Consulta de um veículo ativo pelo id (RF-07)."""

    def __init__(self, veiculos: VeiculoRepository):
        self._veiculos = veiculos

    async def executar(self, id: UUID) -> VeiculoDTO:
        return VeiculoDTO.de_entidade(await self._veiculos.buscar_ativo_por_id(id))
