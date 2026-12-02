from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from domain.value_objects.decisao_orcamento import DecisaoOrcamento
from domain.value_objects.status_os import StatusOS
from infrastructure.database.base import Base


class NotificacaoOrcamentoModel(Base):
    __tablename__ = "notificacoes_orcamento"

    # A chave primária é o identificador enviado pelo sistema externo: o reenvio da mesma
    # notificação encontra o registro original (ADR 0007).
    id_notificacao: Mapped[str] = mapped_column(String(100), primary_key=True)
    numero_os: Mapped[str] = mapped_column(
        String(12), ForeignKey("ordens_servico.numero"), index=True
    )
    # VARCHAR com CHECK, como o status da OS: um valor novo não exige ALTER TYPE.
    decisao: Mapped[DecisaoOrcamento] = mapped_column(
        Enum(
            DecisaoOrcamento,
            name="decisao_orcamento",
            native_enum=False,
            create_constraint=True,
            length=20,
        )
    )
    status_resultante: Mapped[StatusOS] = mapped_column(
        Enum(
            StatusOS,
            name="status_resultante",
            native_enum=False,
            create_constraint=True,
            length=20,
        )
    )
    recebida_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
