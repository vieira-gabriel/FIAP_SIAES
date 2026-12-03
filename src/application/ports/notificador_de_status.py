from abc import ABC, abstractmethod


class NotificadorDeStatus(ABC):
    """Entrega ao cliente o aviso de mudança de status da OS (RF-29, ADR 0008)."""

    @abstractmethod
    async def enviar(self, *, destinatario: str, assunto: str, corpo: str) -> None:
        """O corpo é texto puro. Levanta exceção quando o envio falha."""
