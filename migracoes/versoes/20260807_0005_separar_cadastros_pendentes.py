"""separar cadastros pendentes das contas

Revision ID: 20260807_0005
Revises: 20260807_0004
Create Date: 2026-08-07
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "20260807_0005"
down_revision: str | None = "20260807_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "pending_registrations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("email", sa.String(length=150), nullable=False),
        sa.Column("verification_code_hash", sa.String(length=64), nullable=True),
        sa.Column("verification_code_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("verification_code_sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("verification_send_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("verification_window_started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("verification_attempts", sa.Integer(), server_default="0", nullable=False),
        sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("registration_session_token_hash", sa.String(length=64), nullable=True),
        sa.Column("registration_session_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("pending_registration_expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )

    op.execute(
        """
        INSERT INTO pending_registrations (
            id,
            name,
            email,
            verification_code_hash,
            verification_code_expires_at,
            verification_code_sent_at,
            verification_send_count,
            verification_window_started_at,
            verification_attempts,
            pending_registration_expires_at,
            created_at
        )
        SELECT
            id,
            name,
            email,
            verification_code_hash,
            verification_code_expires_at,
            verification_code_sent_at,
            verification_send_count,
            verification_window_started_at,
            verification_attempts,
            COALESCE(
                pending_registration_expires_at,
                COALESCE(created_at, CURRENT_TIMESTAMP) + INTERVAL '24 hours'
            ),
            COALESCE(created_at, CURRENT_TIMESTAMP)
        FROM users
        WHERE email_verified = false
        """
    )
    op.execute("DELETE FROM users WHERE email_verified = false")

    op.drop_column("users", "pending_registration_expires_at")
    op.drop_column("users", "verification_attempts")
    op.drop_column("users", "verification_window_started_at")
    op.drop_column("users", "verification_send_count")
    op.drop_column("users", "verification_code_sent_at")
    op.drop_column("users", "verification_code_expires_at")
    op.drop_column("users", "verification_code_hash")
    op.alter_column("users", "email_verified", server_default=sa.true())


def downgrade() -> None:
    op.add_column("users", sa.Column("verification_code_hash", sa.String(length=64), nullable=True))
    op.add_column("users", sa.Column("verification_code_expires_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("verification_code_sent_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("verification_send_count", sa.Integer(), server_default="0", nullable=False))
    op.add_column("users", sa.Column("verification_window_started_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("verification_attempts", sa.Integer(), server_default="0", nullable=False))
    op.add_column("users", sa.Column("pending_registration_expires_at", sa.DateTime(timezone=True), nullable=True))

    op.execute(
        """
        INSERT INTO users (
            id,
            name,
            email,
            password_hash,
            email_verified,
            verification_code_hash,
            verification_code_expires_at,
            verification_code_sent_at,
            verification_send_count,
            verification_window_started_at,
            verification_attempts,
            pending_registration_expires_at,
            created_at
        )
        SELECT
            id,
            name,
            email,
            '$2b$12$nVgHo6CiAdtryzdERGkpZe9j7PIYvzmHhr.rA7WyIZStHRDHkc8i6',
            false,
            verification_code_hash,
            verification_code_expires_at,
            verification_code_sent_at,
            verification_send_count,
            verification_window_started_at,
            verification_attempts,
            pending_registration_expires_at,
            created_at
        FROM pending_registrations
        """
    )

    op.drop_table("pending_registrations")
    op.alter_column("users", "email_verified", server_default=sa.false())
