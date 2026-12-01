from domain.value_objects.status_os import StatusOS

STATUS_ENCERRADOS: frozenset[StatusOS] = frozenset(
    {
        StatusOS.FINALIZADA,
        StatusOS.ENTREGUE,
        StatusOS.CANCELADA,
    }
)


class PrioridadeStatusOS:
    """Ordem de prioridade dos status ativos na listagem de OS (ADR 0005, RF-14)."""

    ORDEM: tuple[StatusOS, ...] = (
        StatusOS.EM_EXECUCAO,
        StatusOS.AGUARDANDO_EXECUCAO,
        StatusOS.AGUARDANDO_PECA,
        StatusOS.AGUARDANDO_APROVACAO,
        StatusOS.EM_DIAGNOSTICO,
        StatusOS.RECEBIDA,
    )
    _PESOS: dict[StatusOS, int] = {status: indice for indice, status in enumerate(ORDEM)}

    @classmethod
    def peso(cls, status: StatusOS) -> int:
        return cls._PESOS.get(status, len(cls.ORDEM))
