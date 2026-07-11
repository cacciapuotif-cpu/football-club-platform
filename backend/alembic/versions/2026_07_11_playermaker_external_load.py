"""add Playermaker external load columns

Revision ID: 2026_07_11_playermaker_external_load
Revises: 2026_07_11_ml_data_foundation
Create Date: 2026-07-11
"""

from alembic import op
import sqlalchemy as sa

revision = "2026_07_11_playermaker_external_load"
down_revision = "2026_07_11_ml_data_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("training_load", "rpe", existing_type=sa.Integer(), nullable=True)
    op.alter_column("training_load", "srpe_load", existing_type=sa.Float(), nullable=True)

    op.add_column("training_load", sa.Column("total_distance_m", sa.Float(), nullable=True))
    op.add_column("training_load", sa.Column("work_rate_m_min", sa.Float(), nullable=True))
    op.add_column("training_load", sa.Column("hid_m", sa.Float(), nullable=True))
    op.add_column("training_load", sa.Column("sprint_distance_m", sa.Float(), nullable=True))
    op.add_column("training_load", sa.Column("sprint_count", sa.Integer(), nullable=True))
    op.add_column("training_load", sa.Column("top_speed_ms", sa.Float(), nullable=True))
    op.add_column("training_load", sa.Column("intense_accel_count", sa.Integer(), nullable=True))
    op.add_column("training_load", sa.Column("high_accel_efforts", sa.Integer(), nullable=True))
    op.add_column("training_load", sa.Column("high_decel_efforts", sa.Integer(), nullable=True))
    op.add_column("training_load", sa.Column("session_source", sa.String(length=20), nullable=False, server_default="manual"))
    op.add_column("training_load", sa.Column("external_session_id", sa.String(length=120), nullable=True))
    op.add_column("training_load", sa.Column("aggregated_from_phases", sa.Boolean(), nullable=False, server_default=sa.text("false")))
    op.create_check_constraint(
        "ck_training_load_session_source",
        "training_load",
        "session_source IN ('manual', 'playermaker', 'other')",
    )
    op.create_index(
        "uq_training_load_player_date_external_session",
        "training_load",
        ["player_id", "date", "external_session_id"],
        unique=True,
        postgresql_where=sa.text("external_session_id IS NOT NULL"),
    )
    op.create_index("ix_training_load_external_session_id", "training_load", ["external_session_id"])
    op.create_index("ix_training_load_session_source", "training_load", ["session_source"])

    op.add_column("players", sa.Column("age_group", sa.String(length=50), nullable=True))
    op.add_column("players", sa.Column("external_ref", sa.String(length=255), nullable=True))
    op.create_index("ix_players_external_ref", "players", ["external_ref"])


def downgrade() -> None:
    op.drop_index("ix_players_external_ref", table_name="players")
    op.drop_column("players", "external_ref")
    op.drop_column("players", "age_group")

    op.drop_index("ix_training_load_session_source", table_name="training_load")
    op.drop_index("ix_training_load_external_session_id", table_name="training_load")
    op.drop_index("uq_training_load_player_date_external_session", table_name="training_load")
    op.drop_constraint("ck_training_load_session_source", "training_load", type_="check")
    op.drop_column("training_load", "aggregated_from_phases")
    op.drop_column("training_load", "external_session_id")
    op.drop_column("training_load", "session_source")
    op.drop_column("training_load", "high_decel_efforts")
    op.drop_column("training_load", "high_accel_efforts")
    op.drop_column("training_load", "intense_accel_count")
    op.drop_column("training_load", "top_speed_ms")
    op.drop_column("training_load", "sprint_count")
    op.drop_column("training_load", "sprint_distance_m")
    op.drop_column("training_load", "hid_m")
    op.drop_column("training_load", "work_rate_m_min")
    op.drop_column("training_load", "total_distance_m")

    op.alter_column("training_load", "srpe_load", existing_type=sa.Float(), nullable=False)
    op.alter_column("training_load", "rpe", existing_type=sa.Integer(), nullable=False)
