from typing import Annotated

from fastapi import APIRouter, Depends, status

from application.use_cases.autenticar_usuario import AutenticarUsuario
from presentation.container import obter_autenticar_usuario
from presentation.controllers.autenticacao import login_controller
from presentation.schemas.autenticacao import LoginRequest, TokenResponse
from presentation.schemas.erro import ErroResponse

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post(
    "/login",
    response_model=TokenResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "model": ErroResponse,
            "description": "E-mail ou senha inválidos.",
        }
    },
)
async def login(
    dados: LoginRequest,
    autenticar: Annotated[AutenticarUsuario, Depends(obter_autenticar_usuario)],
) -> TokenResponse:
    """Login de usuário interno com e-mail e senha (RF-01)."""
    return await login_controller(dados, autenticar)
