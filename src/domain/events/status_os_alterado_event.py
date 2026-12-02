from dataclasses import dataclass
from uuid import UUID

from domain.events.domain_event import DomainEvent
from domain.value_objects.numero_os import NumeroOS
from domain.value_objects.status_os import StatusOS


@dataclass(frozen=True, kw_only=True)
class StatusOSAlteradoEvent(DomainEvent):
    """A OS passou a um status que o cliente recebe por e-mail (RF-29, ADR 0008).

    Não passa pelo `EventDispatcher` transacional: a OS o entrega por
    `collect_eventos_de_notificacao`, para o e-mail sair só depois da confirmação da transação.
    O `occurred_on` é o instante da transição gravado no histórico.
    """

    os_id: UUID
    numero: NumeroOS
    status_anterior: StatusOS
    status_novo: StatusOS
