from dataclasses import dataclass
from uuid import UUID

from domain.entities.usuario import Usuario
from domain.value_objects.perfil_usuario import PerfilUsuario


@dataclass(frozen=True)
class UsuarioDTO:
    """Representação de saída de um usuário, sem o hash da senha (RNF-06)."""

    id: UUID
    nome: str
    email: str
    perfil: PerfilUsuario
    ativo: bool

    @classmethod
    def de_entidade(cls, usuario: Usuario) -> "UsuarioDTO":
        return cls(
            id=usuario.id,
            nome=usuario.nome,
            email=usuario.email,
            perfil=usuario.perfil,
            ativo=usuario.ativo,
        )


@dataclass(frozen=True)
class TokenDTO:
    """Token JWT emitido na autenticação (RF-01)."""

    access_token: str
    token_type: str = "bearer"
