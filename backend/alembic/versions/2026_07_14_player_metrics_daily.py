"""player_metrics_daily table for nightly calc_metrics job

Revision ID: 2026_07_14_pmd
Revises: 2026_07_11_src_agn_ingest
Create Date: 2026-07-14
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "2026_07_14_pmd"
down_revision = "2026_07_11_src_agn_ingest"
branch_labels = None
depends_on = None


def _table_exists(table_name: str) -> bool:
    return table_name in sa.inspect(op.get_bind()).get_table_names()


def upgrade() -> None:
    if _table_exists("player_metrics_daily"):
        return
    op.create_table(
        "player_metrics_daily",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("player_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="CASCADE"), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("acwr", sa.Float(), nullable=True),
        sa.Column("monotony", sa.Float(), nullable=True),
        sa.Column("strain", sa.Float(), nullable=True),
        sa.Column("readiness", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("player_id", "date", name="uq_player_metrics_daily_player_date"),
    )
    op.create_index("ix_player_metrics_daily_player_date", "player_metrics_daily", ["player_id", "date"])
    op.create_index("ix_player_metrics_daily_date", "player_metrics_daily", ["date"])


def downgrade() -> None:
    op.drop_index("ix_player_metrics_daily_date", table_name="player_metrics_daily")
    op.drop_index("ix_player_metrics_daily_player_date", table_name="player_metrics_daily")
    op.drop_table("player_metrics_daily")
