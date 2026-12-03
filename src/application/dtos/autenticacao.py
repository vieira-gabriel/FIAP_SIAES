from dataclasses import dataclass


@dataclass(frozen=True)
class TokenDTO:
    """Token JWT emitido na autenticação (RF-01)."""

    access_token: str
    token_type: str = "bearer"
