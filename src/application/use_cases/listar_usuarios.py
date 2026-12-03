from application.dtos.usuario import UsuarioDTO
from domain.repositories.usuario_repository import UsuarioRepository


class ListarUsuarios:
    """Todos os usuários, ativos e desativados, em ordem de nome (RF-03)."""

    def __init__(self, usuarios: UsuarioRepository):
        self._usuarios = usuarios

    async def executar(self) -> list[UsuarioDTO]:
        return [UsuarioDTO.de_entidade(usuario) for usuario in await self._usuarios.listar()]
