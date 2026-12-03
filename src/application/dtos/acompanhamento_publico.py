from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from domain.entities.ordem_servico import OrdemServico


@dataclass(frozen=True)
class PecaPendenteDTO:
    nome: str
    quantidade: int


@dataclass(frozen=True)
class AcompanhamentoDaOSDTO:
    """Visão pública da OS para o cliente (RF-25, RF-26)."""

    numero: str
    status: str
    servicos: tuple[str, ...]
    pecas_pendentes: tuple[PecaPendenteDTO, ...]
    valor_total: Decimal | None
    estimativa_entrega: datetime | None

    @classmethod
    def de_entidade(
        cls, os: OrdemServico, estimativa_entrega: datetime | None
    ) -> "AcompanhamentoDaOSDTO":
        return cls(
            numero=os.numero.valor,
            status=os.status.value,
            servicos=tuple(item.nome for item in os.servicos),
            pecas_pendentes=tuple(
                PecaPendenteDTO(nome=item.nome, quantidade=item.quantidade_pendente)
                for item in os.pecas
                if item.quantidade_pendente > 0
            ),
            valor_total=None if os.orcamento is None else os.orcamento.total.valor,
            estimativa_entrega=estimativa_entrega,
        )
