"""Require temporary password rotation and revoke sessions after resets."""
from alembic import op
import sqlalchemy as sa

revision = "2026_10_07_admin_recovery"
down_revision = "2026_07_14_pdf_view"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("must_change_password", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("users", sa.Column("auth_version", sa.Integer(), nullable=False, server_default="0"))


def downgrade():
    op.drop_column("users", "auth_version")
    op.drop_column("users", "must_change_password")
