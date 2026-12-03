import logging
from datetime import datetime

from application.ports.notificador_de_status import NotificadorDeStatus
from domain.entities.ordem_servico import OrdemServico
from domain.events.status_os_alterado_event import StatusOSAlteradoEvent
from domain.exceptions import EntidadeNaoEncontrada
from domain.repositories.cliente_repository import ClienteRepository
from domain.repositories.ordem_servico_repository import OrdemServicoRepository
from domain.value_objects.status_os import StatusOS
from domain.value_objects.valor import Valor

logger = logging.getLogger(__name__)

_STATUS_PARA_O_CLIENTE = {
    StatusOS.AGUARDANDO_APROVACAO: "Orçamento aguardando aprovação",
    StatusOS.EM_EXECUCAO: "Serviço em execução",
    StatusOS.FINALIZADA: "Veículo pronto para retirada",
    StatusOS.CANCELADA: "Ordem de serviço cancelada",
}


class NotificarClienteDaMudancaDeStatus:
    """Envia ao cliente o e-mail da mudança de status, depois da confirmação da transição (RF-29).

    Roda fora da requisição (ADR 0008): uma falha não chega a ninguém, então é registrada em log
    com o número da OS e o status, sem a mensagem do erro, que pode trazer o e-mail do cliente.
    Não há nova tentativa.
    """

    def __init__(
        self,
        ordens: OrdemServicoRepository,
        clientes: ClienteRepository,
        notificador: NotificadorDeStatus,
        url_publica: str,
    ):
        self._ordens = ordens
        self._clientes = clientes
        self._notificador = notificador
        self._url_publica = url_publica.rstrip("/")

    async def executar(self, evento: StatusOSAlteradoEvent, momento: datetime) -> None:
        try:
            await self._notificar(evento, momento)
        except Exception as erro:
            logger.error(
                "Falha ao enviar o e-mail da OS %s com o status %s (%s).",
                evento.numero.valor,
                evento.status_novo.value,
                type(erro).__name__,
            )

    async def _notificar(self, evento: StatusOSAlteradoEvent, momento: datetime) -> None:
        os = await self._ordens.buscar_por_id(evento.os_id)
        if os is None:
            raise EntidadeNaoEncontrada("Ordem de serviço", evento.os_id)
        cliente = await self._clientes.buscar_por_id(os.cliente_id)
        if cliente is None:
            raise EntidadeNaoEncontrada("Cliente", os.cliente_id)
        numero = evento.numero.valor
        status = _STATUS_PARA_O_CLIENTE[evento.status_novo]
        corpo = "\n\n".join(
            [
                f"Olá, {cliente.nome}.",
                f"Ordem de serviço {numero}: {status}.",
                _detalhe_do_status(os, evento.status_novo, momento),
                f"Acompanhe a sua OS em {self._url_publica}/cliente/#numero={numero}",
                "Para consultar, informe o número da OS e o seu CPF ou CNPJ.",
            ]
        )
        await self._notificador.enviar(
            destinatario=cliente.email, assunto=f"SIAES - OS {numero}: {status}", corpo=corpo
        )


def _detalhe_do_status(os: OrdemServico, status: StatusOS, momento: datetime) -> str:
    """O conteúdo próprio de cada status (blueprint da Fase 2, seção 4.5)."""
    match status:
        case StatusOS.AGUARDANDO_APROVACAO:
            return (
                f"Valor total do orçamento: {_em_reais(os.orcamento.total)}. "
                "Aprove ou recuse o orçamento pela página de acompanhamento."
            )
        case StatusOS.EM_EXECUCAO:
            estimativa = os.estimar_entrega(momento)
            if estimativa is None:
                return "O serviço começou."
            return f"O serviço começou. Estimativa de entrega: {estimativa:%d/%m/%Y}."
        case StatusOS.FINALIZADA:
            return "O serviço terminou, e o veículo está pronto para retirada."
        case _:
            return _motivo_do_cancelamento(os)


def _motivo_do_cancelamento(os: OrdemServico) -> str:
    # O Gerente sempre informa o motivo (RF-23); sem ele, o cancelamento veio da rejeição do
    # orçamento (RF-26).
    registro = next(r for r in reversed(os.historico) if r.status_novo is StatusOS.CANCELADA)
    if registro.motivo:
        return f"Motivo: {registro.motivo}"
    return "O orçamento foi recusado."


def _em_reais(valor: Valor) -> str:
    return "R$ " + f"{valor.valor:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
