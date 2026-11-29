from application.dtos.peca import PecaDTO
from presentation.schemas.peca import PecaResponse


def apresentar_peca(peca: PecaDTO) -> PecaResponse:
    return PecaResponse(
        id=peca.id,
        codigo_referencia=peca.codigo_referencia,
        nome=peca.nome,
        preco_unitario=peca.preco_unitario,
        prazo_reposicao_dias=peca.prazo_reposicao_dias,
        quantidade_fisica=peca.quantidade_fisica,
        quantidade_reservada=peca.quantidade_reservada,
        saldo_disponivel=peca.saldo_disponivel,
    )


def apresentar_pecas(pecas: list[PecaDTO]) -> list[PecaResponse]:
    return [apresentar_peca(peca) for peca in pecas]
