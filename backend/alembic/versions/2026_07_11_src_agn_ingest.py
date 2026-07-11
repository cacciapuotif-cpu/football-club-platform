"""source agnostic external load ingestion

Revision ID: 2026_07_11_src_agn_ingest
Revises: 2026_07_11_pm_external_load
Create Date: 2026-07-11
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "2026_07_11_src_agn_ingest"
down_revision = "2026_07_11_pm_external_load"
branch_labels = None
depends_on = None


def _table_exists(table_name: str) -> bool:
    return table_name in sa.inspect(op.get_bind()).get_table_names()


def _column_exists(table_name: str, column_name: str) -> bool:
    return column_name in {column["name"] for column in sa.inspect(op.get_bind()).get_columns(table_name)}


def upgrade() -> None:
    op.create_table(
        "source_metric_definitions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("source", sa.String(length=50), nullable=False),
        sa.Column("metric", sa.String(length=80), nullable=False),
        sa.Column("threshold_value", sa.Float(), nullable=True),
        sa.Column("threshold_unit", sa.String(length=40), nullable=True),
        sa.Column("note", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("source", "metric", name="uq_source_metric_definitions_source_metric"),
    )
    op.create_index("ix_source_metric_definitions_source", "source_metric_definitions", ["source"])
    op.bulk_insert(
        sa.table(
            "source_metric_definitions",
            sa.column("source", sa.String),
            sa.column("metric", sa.String),
            sa.column("threshold_value", sa.Float),
            sa.column("threshold_unit", sa.String),
            sa.column("note", sa.String),
        ),
        [
            {"source": "playermaker", "metric": "hid", "threshold_value": 5.2, "threshold_unit": "m/s", "note": "High intensity distance threshold in Playermaker Raw Data Dump."},
            {"source": "playermaker", "metric": "sprint_distance", "threshold_value": 6.3, "threshold_unit": "m/s", "note": "Sprint distance threshold in Playermaker Raw Data Dump."},
            {"source": "playermaker", "metric": "intense_accel_decel", "threshold_value": 2.6, "threshold_unit": "m/s^2", "note": "Intense acceleration/deceleration action threshold in Playermaker Raw Data Dump."},
        ],
    )

    op.create_table(
        "player_source_keys",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("player_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source", sa.String(length=50), nullable=False),
        sa.Column("source_key", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("org_id", "source", "source_key", name="uq_player_source_keys_org_source_key"),
    )
    op.create_index("ix_player_source_keys_org_id", "player_source_keys", ["org_id"])
    op.create_index("ix_player_source_keys_player_id", "player_source_keys", ["player_id"])
    op.create_index("ix_player_source_keys_org_player", "player_source_keys", ["org_id", "player_id"])
    op.create_index("ix_player_source_keys_source", "player_source_keys", ["source"])

    op.add_column("training_load", sa.Column("metrics_extra", postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.drop_constraint("ck_training_load_session_source", "training_load", type_="check")
    op.create_check_constraint("ck_training_load_session_source", "training_load", "session_source <> ''")

    if not _table_exists("player_features_daily"):
        op.create_table(
            "player_features_daily",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column("player_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="CASCADE"), nullable=False),
            sa.Column("date", sa.Date(), nullable=False),
            sa.Column("rolling_7d_load", sa.Float(), nullable=True),
            sa.Column("rolling_21d_load", sa.Float(), nullable=True),
            sa.Column("form_score", sa.Float(), nullable=True),
            sa.Column("injury_flag", sa.Boolean(), nullable=False, server_default=sa.text("false")),
            sa.Column("days_since_last_injury", sa.Integer(), nullable=True),
            sa.Column("injuries_last_365d", sa.Integer(), nullable=True),
            sa.Column("noncontact_injuries_last_365d", sa.Integer(), nullable=True),
            sa.Column("is_returning_from_injury", sa.Boolean(), nullable=False, server_default=sa.text("false")),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
            sa.UniqueConstraint("player_id", "date", name="uq_player_date"),
        )
        op.create_index("ix_player_features_daily_organization_id", "player_features_daily", ["organization_id"])
    else:
        for column in (
            sa.Column("days_since_last_injury", sa.Integer(), nullable=True),
            sa.Column("injuries_last_365d", sa.Integer(), nullable=True),
            sa.Column("noncontact_injuries_last_365d", sa.Integer(), nullable=True),
            sa.Column("is_returning_from_injury", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        ):
            if not _column_exists("player_features_daily", column.name):
                op.add_column("player_features_daily", column)


def downgrade() -> None:
    op.drop_column("player_features_daily", "is_returning_from_injury")
    op.drop_column("player_features_daily", "noncontact_injuries_last_365d")
    op.drop_column("player_features_daily", "injuries_last_365d")
    op.drop_column("player_features_daily", "days_since_last_injury")

    op.drop_constraint("ck_training_load_session_source", "training_load", type_="check")
    op.create_check_constraint("ck_training_load_session_source", "training_load", "session_source IN ('manual', 'playermaker', 'other')")
    op.drop_column("training_load", "metrics_extra")

    op.drop_index("ix_player_source_keys_source", table_name="player_source_keys")
    op.drop_index("ix_player_source_keys_org_player", table_name="player_source_keys")
    op.drop_index("ix_player_source_keys_player_id", table_name="player_source_keys")
    op.drop_index("ix_player_source_keys_org_id", table_name="player_source_keys")
    op.drop_table("player_source_keys")

    op.drop_index("ix_source_metric_definitions_source", table_name="source_metric_definitions")
    op.drop_table("source_metric_definitions")
