from uuid import UUID

from application.use_cases.alterar_senha_do_usuario import AlterarSenhaDoUsuario
from application.use_cases.atualizar_usuario import AtualizarUsuario
from application.use_cases.cadastrar_usuario import CadastrarUsuario
from application.use_cases.desativar_usuario import DesativarUsuario
from application.use_cases.detalhar_usuario import DetalharUsuario
from application.use_cases.listar_usuarios import ListarUsuarios
from application.use_cases.reativar_usuario import ReativarUsuario
from presentation.presenters.usuario import apresentar_usuario, apresentar_usuarios
from presentation.schemas.usuario import (
    SenhaRequest,
    UsuarioAtualizacaoRequest,
    UsuarioCadastroRequest,
    UsuarioResponse,
)


async def cadastrar_usuario_controller(
    dados: UsuarioCadastroRequest,
    caso_de_uso: CadastrarUsuario,
) -> UsuarioResponse:
    usuario = await caso_de_uso.executar(dados.nome, dados.email, dados.senha, dados.perfil)
    return apresentar_usuario(usuario)


async def listar_usuarios_controller(caso_de_uso: ListarUsuarios) -> list[UsuarioResponse]:
    return apresentar_usuarios(await caso_de_uso.executar())


async def detalhar_usuario_controller(
    id: UUID,
    caso_de_uso: DetalharUsuario,
) -> UsuarioResponse:
    return apresentar_usuario(await caso_de_uso.executar(id))


async def atualizar_usuario_controller(
    id: UUID,
    dados: UsuarioAtualizacaoRequest,
    responsavel_id: UUID,
    caso_de_uso: AtualizarUsuario,
) -> UsuarioResponse:
    usuario = await caso_de_uso.executar(id, dados.nome, dados.email, dados.perfil, responsavel_id)
    return apresentar_usuario(usuario)


async def alterar_senha_controller(
    id: UUID,
    dados: SenhaRequest,
    caso_de_uso: AlterarSenhaDoUsuario,
) -> None:
    await caso_de_uso.executar(id, dados.senha)


async def desativar_usuario_controller(
    id: UUID,
    responsavel_id: UUID,
    caso_de_uso: DesativarUsuario,
) -> None:
    await caso_de_uso.executar(id, responsavel_id)


async def reativar_usuario_controller(
    id: UUID,
    caso_de_uso: ReativarUsuario,
) -> None:
    await caso_de_uso.executar(id)
