from application.dtos.usuario import TokenDTO
from presentation.schemas.autenticacao import TokenResponse


def apresentar_token(token: TokenDTO) -> TokenResponse:
    return TokenResponse(access_token=token.access_token)
