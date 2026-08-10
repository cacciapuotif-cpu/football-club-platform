"""Add append-only audit and WhatsApp dispatch logs.

Revision ID: 0002_audit_dispatch_logs
Revises: 0001_initial_schema
Create Date: 2026-08-08
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_audit_dispatch_logs"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


DISPATCH_STATUS = postgresql.ENUM(
    "sent",
    "failed",
    "opted_out",
    name="dispatch_status",
    schema="core",
    create_type=False,
)


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS audit")

    op.create_table(
        "data_access_log",
        sa.Column(
            "id",
            sa.BigInteger(),
            sa.Identity(always=True),
            nullable=False,
        ),
        sa.Column("actor_id", sa.Text(), nullable=False),
        sa.Column(
            "action",
            sa.Text(),
            server_default=sa.text("'read'"),
            nullable=False,
        ),
        sa.Column("athlete_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("response_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("context", sa.Text(), nullable=True),
        sa.Column(
            "accessed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        schema="audit",
    )

    op.execute(
        "CREATE TYPE core.dispatch_status AS ENUM ('sent','failed','opted_out')"
    )

    op.create_table(
        "whatsapp_dispatch_log",
        sa.Column(
            "id",
            sa.BigInteger(),
            sa.Identity(always=True),
            nullable=False,
        ),
        sa.Column("athlete_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("questionnaire_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token_suffix", sa.Text(), nullable=True),
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column("provider_msg_id", sa.Text(), nullable=True),
        sa.Column("status", DISPATCH_STATUS, nullable=False),
        sa.Column("error_code", sa.Text(), nullable=True),
        sa.Column(
            "dispatched_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["athlete_id"],
            ["core.athlete.athlete_id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["questionnaire_id"],
            ["core.questionnaire.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        schema="core",
    )

    op.create_index(
        "ix_dispatch_athlete",
        "whatsapp_dispatch_log",
        ["athlete_id", "dispatched_at"],
        schema="core",
    )

    op.execute("GRANT USAGE ON SCHEMA audit TO app_role")
    op.execute("GRANT INSERT, SELECT ON audit.data_access_log TO app_role")
    op.execute("GRANT INSERT, SELECT ON core.whatsapp_dispatch_log TO app_role")


def downgrade() -> None:
    op.execute("REVOKE INSERT, SELECT ON core.whatsapp_dispatch_log FROM app_role")
    op.execute("REVOKE INSERT, SELECT ON audit.data_access_log FROM app_role")
    op.execute("REVOKE USAGE ON SCHEMA audit FROM app_role")

    op.drop_index(
        "ix_dispatch_athlete",
        table_name="whatsapp_dispatch_log",
        schema="core",
    )
    op.drop_table("whatsapp_dispatch_log", schema="core")
    op.execute("DROP TYPE IF EXISTS core.dispatch_status")
    op.drop_table("data_access_log", schema="audit")
    op.execute("DROP SCHEMA IF EXISTS audit")
