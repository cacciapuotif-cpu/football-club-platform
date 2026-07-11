"""add ML data foundation injury events and training load

Revision ID: 2026_07_11_ml_data_foundation
Revises: 2026_04_04_alerts
Create Date: 2026-07-11
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "2026_07_11_ml_data_foundation"
down_revision = "2026_04_04_alerts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "injury_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("player_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="CASCADE"), nullable=False),
        sa.Column("date_onset", sa.Date(), nullable=False),
        sa.Column("date_return", sa.Date(), nullable=True),
        sa.Column("injury_type", sa.String(length=20), nullable=False),
        sa.Column("body_location", sa.String(length=120), nullable=False),
        sa.Column("severity_days_lost", sa.Integer(), nullable=True),
        sa.Column("mechanism", sa.String(length=20), nullable=False, server_default="unknown"),
        sa.Column("is_recurrence", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("injury_type IN ('muscle', 'joint', 'bone', 'tendon', 'other')", name="ck_injury_events_type"),
        sa.CheckConstraint("mechanism IN ('contact', 'non_contact', 'overuse', 'unknown')", name="ck_injury_events_mechanism"),
        sa.CheckConstraint("date_return IS NULL OR date_return >= date_onset", name="ck_injury_events_return_after_onset"),
        sa.CheckConstraint("severity_days_lost IS NULL OR severity_days_lost >= 0", name="ck_injury_events_severity_non_negative"),
    )
    op.create_index("ix_injury_events_org_id", "injury_events", ["org_id"])
    op.create_index("ix_injury_events_player_id", "injury_events", ["player_id"])
    op.create_index("ix_injury_events_date_onset", "injury_events", ["date_onset"])
    op.create_index("ix_injury_events_created_by", "injury_events", ["created_by"])
    op.create_index("ix_injury_events_org_player_onset", "injury_events", ["org_id", "player_id", "date_onset"])

    op.create_table(
        "training_load",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("player_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("players.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("training_sessions.id", ondelete="SET NULL"), nullable=True),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("duration_min", sa.Integer(), nullable=False),
        sa.Column("rpe", sa.Integer(), nullable=False),
        sa.Column("srpe_load", sa.Float(), nullable=False),
        sa.Column("session_type", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("player_id", "session_id", name="uq_training_load_player_session"),
        sa.CheckConstraint("duration_min > 0", name="ck_training_load_duration_positive"),
        sa.CheckConstraint("rpe BETWEEN 1 AND 10", name="ck_training_load_rpe_range"),
        sa.CheckConstraint("srpe_load = duration_min * rpe", name="ck_training_load_srpe_calculated"),
    )
    op.create_index("ix_training_load_org_id", "training_load", ["org_id"])
    op.create_index("ix_training_load_player_id", "training_load", ["player_id"])
    op.create_index("ix_training_load_session_id", "training_load", ["session_id"])
    op.create_index("ix_training_load_date", "training_load", ["date"])
    op.create_index("ix_training_load_org_player_date", "training_load", ["org_id", "player_id", "date"])

    op.add_column("wellness_data", sa.Column("hooper_sleep_quality", sa.Integer(), nullable=True))
    op.add_column("wellness_data", sa.Column("hooper_fatigue", sa.Integer(), nullable=True))
    op.add_column("wellness_data", sa.Column("hooper_muscle_soreness", sa.Integer(), nullable=True))
    op.add_column("wellness_data", sa.Column("hooper_stress", sa.Integer(), nullable=True))
    op.create_check_constraint("ck_wellness_hooper_sleep_quality", "wellness_data", "hooper_sleep_quality IS NULL OR hooper_sleep_quality BETWEEN 1 AND 7")
    op.create_check_constraint("ck_wellness_hooper_fatigue", "wellness_data", "hooper_fatigue IS NULL OR hooper_fatigue BETWEEN 1 AND 7")
    op.create_check_constraint("ck_wellness_hooper_muscle_soreness", "wellness_data", "hooper_muscle_soreness IS NULL OR hooper_muscle_soreness BETWEEN 1 AND 7")
    op.create_check_constraint("ck_wellness_hooper_stress", "wellness_data", "hooper_stress IS NULL OR hooper_stress BETWEEN 1 AND 7")


def downgrade() -> None:
    op.drop_constraint("ck_wellness_hooper_stress", "wellness_data", type_="check")
    op.drop_constraint("ck_wellness_hooper_muscle_soreness", "wellness_data", type_="check")
    op.drop_constraint("ck_wellness_hooper_fatigue", "wellness_data", type_="check")
    op.drop_constraint("ck_wellness_hooper_sleep_quality", "wellness_data", type_="check")
    op.drop_column("wellness_data", "hooper_stress")
    op.drop_column("wellness_data", "hooper_muscle_soreness")
    op.drop_column("wellness_data", "hooper_fatigue")
    op.drop_column("wellness_data", "hooper_sleep_quality")

    op.drop_index("ix_training_load_org_player_date", table_name="training_load")
    op.drop_index("ix_training_load_date", table_name="training_load")
    op.drop_index("ix_training_load_session_id", table_name="training_load")
    op.drop_index("ix_training_load_player_id", table_name="training_load")
    op.drop_index("ix_training_load_org_id", table_name="training_load")
    op.drop_table("training_load")

    op.drop_index("ix_injury_events_org_player_onset", table_name="injury_events")
    op.drop_index("ix_injury_events_created_by", table_name="injury_events")
    op.drop_index("ix_injury_events_date_onset", table_name="injury_events")
    op.drop_index("ix_injury_events_player_id", table_name="injury_events")
    op.drop_index("ix_injury_events_org_id", table_name="injury_events")
    op.drop_table("injury_events")
