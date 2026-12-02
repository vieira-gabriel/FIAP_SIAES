from enum import StrEnum


class DecisaoOrcamento(StrEnum):
    """Decisão do cliente informada pelo sistema externo no webhook (RF-28, ADR 0007)."""

    APROVADO = "APROVADO"
    RECUSADO = "RECUSADO"
