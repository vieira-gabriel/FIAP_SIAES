"""cria tabela notificacoes_orcamento

Notificações de decisão do orçamento recebidas pelo webhook, com o identificador da notificação
como chave, base da idempotência do reenvio (RF-28, ADR 0007).

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-02 12:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: str | Sequence[str] | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_STATUS_OS = (
    "RECEBIDA",
    "EM_DIAGNOSTICO",
    "AGUARDANDO_APROVACAO",
    "AGUARDANDO_PECA",
    "AGUARDANDO_EXECUCAO",
    "EM_EXECUCAO",
    "FINALIZADA",
    "ENTREGUE",
    "CANCELADA",
)


def upgrade() -> None:
    op.create_table(
        "notificacoes_orcamento",
        sa.Column("id_notificacao", sa.String(length=100), nullable=False),
        sa.Column("numero_os", sa.String(length=12), nullable=False),
        sa.Column(
            "decisao",
            sa.Enum(
                "APROVADO",
                "RECUSADO",
                name="decisao_orcamento",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column(
            "status_resultante",
            sa.Enum(
                *_STATUS_OS,
                name="status_resultante",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("recebida_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["numero_os"], ["ordens_servico.numero"]),
        sa.PrimaryKeyConstraint("id_notificacao"),
    )
    op.create_index(
        op.f("ix_notificacoes_orcamento_numero_os"),
        "notificacoes_orcamento",
        ["numero_os"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_notificacoes_orcamento_numero_os"), table_name="notificacoes_orcamento")
    op.drop_table("notificacoes_orcamento")
