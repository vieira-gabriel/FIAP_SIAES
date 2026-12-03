from fastapi import HTTPException, status

from application.use_cases.autenticar_usuario import AutenticarUsuario
from domain.exceptions import CredenciaisInvalidas
from presentation.presenters.autenticacao import apresentar_token
from presentation.schemas.autenticacao import LoginRequest, TokenResponse


async def login_controller(
    dados: LoginRequest,
    caso_de_uso: AutenticarUsuario,
) -> TokenResponse:
    try:
        token = await caso_de_uso.executar(dados.email, dados.senha)
    except CredenciaisInvalidas as erro:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(erro),
            headers={"WWW-Authenticate": "Bearer"},
        ) from erro
    return apresentar_token(token)
