from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from domain.entities.estoque_peca import EstoquePeca
from domain.entities.peca import Peca


@dataclass(frozen=True)
class PecaDTO:
    """Representação de saída de uma peça com as quantidades do estoque (RF-12)."""

    id: UUID
    codigo_referencia: str
    nome: str
    preco_unitario: Decimal
    prazo_reposicao_dias: int
    quantidade_fisica: int
    quantidade_reservada: int
    saldo_disponivel: int

    @classmethod
    def de_entidades(cls, peca: Peca, estoque: EstoquePeca) -> "PecaDTO":
        return cls(
            id=peca.id,
            codigo_referencia=peca.codigo_referencia,
            nome=peca.nome,
            preco_unitario=peca.preco_unitario.valor,
            prazo_reposicao_dias=peca.prazo_reposicao_dias,
            quantidade_fisica=estoque.quantidade_fisica,
            quantidade_reservada=estoque.quantidade_reservada,
            saldo_disponivel=estoque.saldo_disponivel(),
        )
