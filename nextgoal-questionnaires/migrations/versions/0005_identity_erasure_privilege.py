"""Allow PII erasure only through the identity service role.

Revision ID: 0005_identity_erasure_privilege
Revises: 0004_whatsapp_optin_consent
Create Date: 2026-08-08
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0005_identity_erasure_privilege"
down_revision: str | None = "0004_whatsapp_optin_consent"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "GRANT DELETE ON restricted.athlete_identity TO identity_service_role"
    )


def downgrade() -> None:
    op.execute(
        "REVOKE DELETE ON restricted.athlete_identity FROM identity_service_role"
    )
