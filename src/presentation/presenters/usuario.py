from application.dtos.usuario import UsuarioDTO
from presentation.schemas.usuario import UsuarioResponse


def apresentar_usuario(usuario: UsuarioDTO) -> UsuarioResponse:
    return UsuarioResponse(
        id=usuario.id,
        nome=usuario.nome,
        email=usuario.email,
        perfil=usuario.perfil,
        ativo=usuario.ativo,
    )


def apresentar_usuarios(usuarios: list[UsuarioDTO]) -> list[UsuarioResponse]:
    return [apresentar_usuario(usuario) for usuario in usuarios]
