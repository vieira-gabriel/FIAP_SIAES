"""Validação do token e checagem de perfil nas rotas administrativas e operacionais.

Uso em uma rota:

    @router.post("/servicos", dependencies=[Depends(exigir_perfis(PerfilUsuario.GERENTE))])

ou, quando a rota precisa do usuário logado:

    def rota(usuario: Annotated[UsuarioAutenticado, Depends(obter_usuario_autenticado)]): ...

O webhook de decisão do orçamento não usa token: a rota declara `Depends(exigir_chave_do_webhook)`.

O `TokenService` vem de `presentation/container.py`, que é quem conhece as implementações; assim
este módulo não importa a infraestrutura (guia, seção 2.1).
"""

import hmac
from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer

from application.ports.token_service import TokenInvalido, TokenService, UsuarioAutenticado
from domain.value_objects.perfil_usuario import PerfilUsuario
from presentation.container import obter_chave_do_webhook, obter_token_service

_bearer = HTTPBearer(auto_error=False)
_chave_de_api = APIKeyHeader(name="X-API-Key", auto_error=False)


def obter_usuario_autenticado(
    credenciais: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    token_service: Annotated[TokenService, Depends(obter_token_service)],
) -> UsuarioAutenticado:
    """Sem token ou com token inválido/expirado: `401` (RF-01, RNF-03)."""
    if credenciais is None:
        raise _nao_autenticado("Token de acesso ausente.")
    try:
        return token_service.validar(credenciais.credentials)
    except TokenInvalido as erro:
        raise _nao_autenticado("Token de acesso inválido ou expirado.") from erro


def exigir_perfis(*perfis: PerfilUsuario) -> Callable[..., UsuarioAutenticado]:
    """Perfil do token sem permissão para a rota: `403` (RF-02, RNF-03)."""
    if not perfis:
        raise ValueError("Informe ao menos um perfil autorizado.")
    permitidos = frozenset(perfis)

    def verificar_perfil(
        usuario: Annotated[UsuarioAutenticado, Depends(obter_usuario_autenticado)],
    ) -> UsuarioAutenticado:
        if usuario.perfil not in permitidos:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Perfil sem permissão para esta operação.",
            )
        return usuario

    return verificar_perfil


def exigir_chave_do_webhook(
    chave_recebida: Annotated[str | None, Depends(_chave_de_api)],
    chave_do_webhook: Annotated[str, Depends(obter_chave_do_webhook)],
) -> None:
    """Chave ausente ou errada: `401` (RF-28, ADR 0007).

    A comparação em tempo constante não revela, pela demora da resposta, quantos caracteres
    iniciais da chave estão certos. Os bytes evitam o erro do `compare_digest` com texto não ASCII.
    """
    if chave_recebida is None or not hmac.compare_digest(
        chave_recebida.encode(), chave_do_webhook.encode()
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Chave de API ausente ou inválida."
        )


def _nao_autenticado(detalhe: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detalhe,
        headers={"WWW-Authenticate": "Bearer"},
    )
