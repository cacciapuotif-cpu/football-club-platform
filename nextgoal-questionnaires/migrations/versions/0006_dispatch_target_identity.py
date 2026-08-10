"""Persist the pseudonymous dispatch target used by aggregate reporting.

Revision ID: 0006_dispatch_target_identity
Revises: 0005_identity_erasure_privilege
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0006_dispatch_target_identity"
down_revision: str | None = "0005_identity_erasure_privilege"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Nullable preserves old append-only rows that predate target persistence.
    # New dispatches always populate session_date; unattributed legacy rows are
    # reported separately and never included in response-rate denominators.
    op.add_column(
        "whatsapp_dispatch_log",
        sa.Column("session_date", sa.Date(), nullable=True),
        schema="core",
    )
    op.add_column(
        "whatsapp_dispatch_log",
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=True),
        schema="core",
    )
    op.create_foreign_key(
        "fk_dispatch_session",
        "whatsapp_dispatch_log",
        "wearable_session",
        ["session_id"],
        ["session_id"],
        source_schema="core",
        referent_schema="core",
    )
    op.create_index(
        "ix_dispatch_target",
        "whatsapp_dispatch_log",
        ["athlete_id", "questionnaire_id", "session_date", "session_id"],
        schema="core",
    )


def downgrade() -> None:
    op.drop_index(
        "ix_dispatch_target",
        table_name="whatsapp_dispatch_log",
        schema="core",
    )
    op.drop_constraint(
        "fk_dispatch_session",
        "whatsapp_dispatch_log",
        schema="core",
        type_="foreignkey",
    )
    op.drop_column("whatsapp_dispatch_log", "session_id", schema="core")
    op.drop_column("whatsapp_dispatch_log", "session_date", schema="core")
