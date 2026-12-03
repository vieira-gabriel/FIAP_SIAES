from typing import Annotated

from fastapi import APIRouter, Depends, status

from application.use_cases.decidir_orcamento_por_notificacao import DecidirOrcamentoPorNotificacao
from presentation.container import obter_decidir_orcamento_por_notificacao
from presentation.controllers.notificacao_orcamento import (
    decidir_orcamento_por_notificacao_controller,
)
from presentation.middlewares.dependencies import exigir_chave_do_webhook
from presentation.schemas.erro import ErroResponse
from presentation.schemas.webhook import NotificacaoOrcamentoRequest, NotificacaoOrcamentoResponse

# Sem JWT e sem o limite público: a chave de API já restringe o acesso (ADR 0007).
router = APIRouter(
    prefix="/webhooks",
    tags=["Webhooks"],
    dependencies=[Depends(exigir_chave_do_webhook)],
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "model": ErroResponse,
            "description": "Chave de API ausente ou inválida.",
        },
    },
)


@router.post(
    "/orcamento",
    responses={
        status.HTTP_400_BAD_REQUEST: {
            "model": ErroResponse,
            "description": "Identificador da notificação em branco ou com o caractere `<`.",
        },
        status.HTTP_404_NOT_FOUND: {
            "model": ErroResponse,
            "description": "Número da OS inexistente ou malformado.",
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "model": ErroResponse,
            "description": (
                "Corpo fora do formato, OS fora de `AGUARDANDO_APROVACAO` ou `id_notificacao` já "
                "recebido com outra OS ou outra decisão (`NOTIFICACAO_DIVERGENTE`)."
            ),
        },
    },
)
async def decidir_orcamento(
    dados: NotificacaoOrcamentoRequest,
    decidir: Annotated[
        DecidirOrcamentoPorNotificacao,
        Depends(obter_decidir_orcamento_por_notificacao, scope="function"),
    ],
) -> NotificacaoOrcamentoResponse:
    """Um sistema externo informa a decisão do cliente sobre o orçamento, com a chave no
    cabeçalho `X-API-Key` (RF-28). `APROVADO` leva a OS a `AGUARDANDO_EXECUCAO`, ou a
    `AGUARDANDO_PECA` se houver peça pendente; `RECUSADO` a cancela e devolve as peças reservadas
    ao estoque. O reenvio com o mesmo `id_notificacao`, a mesma OS e a mesma decisão devolve a
    resposta original, sem efeito novo."""
    return await decidir_orcamento_por_notificacao_controller(dados, decidir)
