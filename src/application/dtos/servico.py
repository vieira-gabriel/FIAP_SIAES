from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from domain.entities.servico import Servico


@dataclass(frozen=True)
class ServicoDTO:
    """Representação de saída de um serviço do catálogo (RF-10, RF-11)."""

    id: UUID
    codigo: str
    nome: str
    descricao: str
    valor_base: Decimal
    tempo_estimado_minutos: int

    @classmethod
    def de_entidade(cls, servico: Servico) -> "ServicoDTO":
        return cls(
            id=servico.id,
            codigo=servico.codigo,
            nome=servico.nome,
            descricao=servico.descricao,
            valor_base=servico.valor_base.valor,
            tempo_estimado_minutos=servico.tempo_estimado_minutos,
        )
