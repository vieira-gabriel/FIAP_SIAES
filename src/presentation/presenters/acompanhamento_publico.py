from application.dtos.acompanhamento_publico import AcompanhamentoDaOS
from presentation.schemas.acompanhamento_publico import (
    AcompanhamentoResponse,
    PecaPendenteResponse,
)


def apresentar_acompanhamento(acompanhamento: AcompanhamentoDaOS) -> AcompanhamentoResponse:
    return AcompanhamentoResponse(
        numero=acompanhamento.numero,
        status=acompanhamento.status,
        servicos=list(acompanhamento.servicos),
        pecas_pendentes=[
            PecaPendenteResponse(nome=item.nome, quantidade=item.quantidade)
            for item in acompanhamento.pecas_pendentes
        ],
        valor_total=acompanhamento.valor_total,
        estimativa_entrega=acompanhamento.estimativa_entrega,
    )
