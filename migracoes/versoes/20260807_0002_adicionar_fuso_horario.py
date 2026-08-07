"""adicionar fuso horário às datas

Revisão: 20260807_0002
Revisão anterior: 20260807_0001
Criada em: 2026-08-07
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260807_0002"
down_revision: str | None = "20260807_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    for tabela in ("users", "subjects", "tasks"):
        op.alter_column(
            tabela,
            "created_at",
            existing_type=sa.DateTime(),
            type_=sa.DateTime(timezone=True),
            existing_nullable=True,
            postgresql_using="created_at AT TIME ZONE 'UTC'",
        )


def downgrade() -> None:
    for tabela in ("tasks", "subjects", "users"):
        op.alter_column(
            tabela,
            "created_at",
            existing_type=sa.DateTime(timezone=True),
            type_=sa.DateTime(),
            existing_nullable=True,
            postgresql_using="created_at AT TIME ZONE 'UTC'",
        )
