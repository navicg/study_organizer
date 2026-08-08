"""expirar cadastros pendentes

Revision ID: 20260807_0004
Revises: 20260807_0003
Create Date: 2026-08-07
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260807_0004"
down_revision: str | None = "20260807_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("pending_registration_expires_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.execute(
        """
        UPDATE users
        SET pending_registration_expires_at = created_at + INTERVAL '24 hours'
        WHERE email_verified = false
        """
    )


def downgrade() -> None:
    op.drop_column("users", "pending_registration_expires_at")
