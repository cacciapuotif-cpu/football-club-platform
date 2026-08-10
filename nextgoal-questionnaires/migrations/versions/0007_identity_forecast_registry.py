"""Add idempotent athlete provisioning support and the P0 forecast registry.

Revision ID: 0007_identity_forecast_registry
Revises: 0006_dispatch_target_identity
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0007_identity_forecast_registry"
down_revision: str | None = "0006_dispatch_target_identity"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

FORECAST_TARGETS = "'readiness','wellness_index','srpe_load','acwr_ewma'"


def upgrade() -> None:
    op.create_table(
        "forecast_backtest",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("target", sa.Text(), nullable=False),
        sa.Column("model", sa.Text(), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column(
            "metrics",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "computed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            f"target IN ({FORECAST_TARGETS})",
            name="ck_forecast_backtest_target",
        ),
        sa.PrimaryKeyConstraint("id"),
        schema="core",
    )
    op.create_index(
        "ix_forecast_backtest_current",
        "forecast_backtest",
        ["target", "model", sa.text("computed_at DESC")],
        schema="core",
    )

    op.create_table(
        "forecast_point",
        sa.Column("athlete_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("target", sa.Text(), nullable=False),
        sa.Column("model", sa.Text(), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("horizon_date", sa.Date(), nullable=False),
        sa.Column("point", sa.Numeric(), nullable=False),
        sa.Column("lower", sa.Numeric(), nullable=False),
        sa.Column("upper", sa.Numeric(), nullable=False),
        sa.CheckConstraint(
            f"target IN ({FORECAST_TARGETS})",
            name="ck_forecast_point_target",
        ),
        sa.CheckConstraint(
            "lower <= point AND point <= upper",
            name="ck_forecast_point_interval",
        ),
        sa.ForeignKeyConstraint(
            ["athlete_id"],
            ["core.athlete.athlete_id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "athlete_id",
            "target",
            "model",
            "generated_at",
            "horizon_date",
        ),
        schema="core",
    )
    op.create_index(
        "ix_forecast_point_latest",
        "forecast_point",
        ["athlete_id", "target", "model", sa.text("generated_at DESC")],
        schema="core",
    )

    # The view deliberately reflects only the last result per target/model.
    # A model that later fails therefore loses its validated status immediately.
    op.execute(
        """
        CREATE VIEW core.forecast_validation AS
        SELECT DISTINCT ON (target, model)
               target, model, passed, computed_at AS as_of
        FROM core.forecast_backtest
        ORDER BY target, model, computed_at DESC, id DESC
        """
    )

    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE ON "
        "core.forecast_backtest, core.forecast_point TO app_role"
    )
    op.execute("GRANT SELECT ON core.forecast_validation TO app_role")
    op.execute(
        "GRANT USAGE, SELECT ON SEQUENCE core.forecast_backtest_id_seq TO app_role"
    )


def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS core.forecast_validation")
    op.drop_index(
        "ix_forecast_point_latest",
        table_name="forecast_point",
        schema="core",
    )
    op.drop_table("forecast_point", schema="core")
    op.drop_index(
        "ix_forecast_backtest_current",
        table_name="forecast_backtest",
        schema="core",
    )
    op.drop_table("forecast_backtest", schema="core")
