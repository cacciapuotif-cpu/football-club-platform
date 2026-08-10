"""Add WhatsApp contact opt-in to the consent enum.

Revision ID: 0004_whatsapp_optin_consent
Revises: 0003_conservative_minor_boundary
Create Date: 2026-08-08
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0004_whatsapp_optin_consent"
down_revision: str | None = "0003_conservative_minor_boundary"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # PostgreSQL requires ADD VALUE to be committed before the new enum value can
    # be used. Keep it outside Alembic's surrounding migration transaction.
    with op.get_context().autocommit_block():
        op.execute(
            "ALTER TYPE core.consent_type "
            "ADD VALUE IF NOT EXISTS 'whatsapp_optin'"
        )


def downgrade() -> None:
    # PostgreSQL has no DROP VALUE for enums. This is intentionally a no-op:
    # removing the label would require recreating the type and every dependency.
    # A later upgrade remains safe because ADD VALUE uses IF NOT EXISTS.
    pass
