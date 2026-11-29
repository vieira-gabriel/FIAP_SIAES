from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from domain.entities.cliente import Cliente


@dataclass(frozen=True)
class ClienteDTO:
    """Representação de saída de um cliente (RF-04, RF-05)."""

    id: UUID
    nome: str
    documento: str
    tipo_documento: Literal["CPF", "CNPJ"]
    email: str
    telefone: str

    @classmethod
    def de_entidade(cls, cliente: Cliente) -> "ClienteDTO":
        return cls(
            id=cliente.id,
            nome=cliente.nome,
            documento=cliente.documento.valor,
            tipo_documento=type(cliente.documento).__name__,
            email=cliente.email,
            telefone=cliente.telefone,
        )
