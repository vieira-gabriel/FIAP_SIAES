from application.dtos.cliente import ClienteDTO
from domain.repositories.cliente_repository import ClienteRepository


class ListarClientes:
    """Clientes ativos, em ordem de nome; os excluídos ficam fora (RF-04, RF-06)."""

    def __init__(self, clientes: ClienteRepository):
        self._clientes = clientes

    async def executar(self) -> list[ClienteDTO]:
        return [ClienteDTO.de_entidade(cliente) for cliente in await self._clientes.listar()]
