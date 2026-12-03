from uuid import UUID

from application.dtos.usuario import UsuarioDTO
from domain.repositories.usuario_repository import UsuarioRepository


class DetalharUsuario:
    def __init__(self, usuarios: UsuarioRepository):
        self._usuarios = usuarios

    async def executar(self, id: UUID) -> UsuarioDTO:
        return UsuarioDTO.de_entidade(await self._usuarios.buscar_existente_por_id(id))
