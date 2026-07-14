"""flag synthetic seed rows in wellness_readings

Revision ID: 2026_07_14_synth_flag
Revises: 2026_07_14_pmd
Create Date: 2026-07-14
"""

from alembic import op
import sqlalchemy as sa

revision = "2026_07_14_synth_flag"
down_revision = "2026_07_14_pmd"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "wellness_readings",
        sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    # All rows present at migration time are demo seed (sources SURVEY/WEARABLE,
    # generated Aug 2025 - Feb 2026). Real ingestion paths write after this flag exists.
    op.execute("UPDATE wellness_readings SET is_synthetic = true")
    op.create_index(
        "ix_wellness_readings_is_synthetic",
        "wellness_readings",
        ["is_synthetic"],
    )

    op.add_column(
        "wellness_data",
        sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    # 21,240 of 21,242 rows were inserted in a single seed batch on 2026-02-27.
    op.execute("UPDATE wellness_data SET is_synthetic = true WHERE created_at::date = '2026-02-27'")
    op.create_index(
        "ix_wellness_data_is_synthetic",
        "wellness_data",
        ["is_synthetic"],
    )


def downgrade() -> None:
    op.drop_index("ix_wellness_data_is_synthetic", table_name="wellness_data")
    op.drop_column("wellness_data", "is_synthetic")
    op.drop_index("ix_wellness_readings_is_synthetic", table_name="wellness_readings")
    op.drop_column("wellness_readings", "is_synthetic")
