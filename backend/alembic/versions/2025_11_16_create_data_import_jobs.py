"""create data_import_jobs table for Data Hub

Revision ID: 2025_11_16_data_import
Revises: 2025_11_13_sync_ops
Create Date: 2025-11-16 00:00:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "2025_11_16_data_import"
down_revision: str | None = "2025_11_13_sync_ops"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    # Create data_import_jobs table
    op.create_table(
        "data_import_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("job_type", sa.String(length=50), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.Column("metadata_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("error_message", sa.String(length=1000), nullable=True),
        sa.Column("rows_processed", sa.Integer(), nullable=True),
        sa.Column("rows_failed", sa.Integer(), nullable=True),
        sa.Column("rows_success", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("timezone('utc', now())"),
            nullable=False,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
    )

    # Create indexes for performance
    op.create_index("ix_data_import_jobs_organization_id", "data_import_jobs", ["organization_id"])
    op.create_index("ix_data_import_jobs_job_type", "data_import_jobs", ["job_type"])
    op.create_index("ix_data_import_jobs_status", "data_import_jobs", ["status"])
    op.create_index("ix_data_import_jobs_created_at", "data_import_jobs", ["created_at"])

    # Create foreign key to organizations
    op.create_foreign_key(
        "fk_data_import_jobs_organization",
        "data_import_jobs",
        "organizations",
        ["organization_id"],
        ["id"],
        ondelete="CASCADE",
    )

    # Enable Row-Level Security for multi-tenancy
    op.execute("ALTER TABLE data_import_jobs ENABLE ROW LEVEL SECURITY;")

    # Create RLS policy for tenant isolation
    op.execute(
        """
        CREATE POLICY data_import_jobs_tenant_isolation
        ON data_import_jobs
        USING (organization_id = current_setting('app.tenant_id')::uuid);
        """
    )


def downgrade() -> None:
    # Drop RLS policy
    op.execute("DROP POLICY IF EXISTS data_import_jobs_tenant_isolation ON data_import_jobs;")

    # Drop foreign key
    op.drop_constraint("fk_data_import_jobs_organization", "data_import_jobs", type_="foreignkey")

    # Drop indexes
    op.drop_index("ix_data_import_jobs_created_at", table_name="data_import_jobs")
    op.drop_index("ix_data_import_jobs_status", table_name="data_import_jobs")
    op.drop_index("ix_data_import_jobs_job_type", table_name="data_import_jobs")
    op.drop_index("ix_data_import_jobs_organization_id", table_name="data_import_jobs")

    # Drop table
    op.drop_table("data_import_jobs")
