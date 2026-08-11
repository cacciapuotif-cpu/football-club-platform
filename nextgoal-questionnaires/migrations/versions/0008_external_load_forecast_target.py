"""Allow an explicitly labelled external-distance forecast target.

Revision ID: 0008_external_load_forecast
Revises: 0007_identity_forecast_registry
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0008_external_load_forecast"
down_revision: str | None = "0007_identity_forecast_registry"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD_TARGETS = "'readiness','wellness_index','srpe_load','acwr_ewma'"
NEW_TARGETS = f"{OLD_TARGETS},'external_load_distance'"


def _replace_constraints(targets: str) -> None:
    op.drop_constraint(
        "ck_forecast_backtest_target",
        "forecast_backtest",
        schema="core",
        type_="check",
    )
    op.drop_constraint(
        "ck_forecast_point_target",
        "forecast_point",
        schema="core",
        type_="check",
    )
    op.create_check_constraint(
        "ck_forecast_backtest_target",
        "forecast_backtest",
        f"target IN ({targets})",
        schema="core",
    )
    op.create_check_constraint(
        "ck_forecast_point_target",
        "forecast_point",
        f"target IN ({targets})",
        schema="core",
    )


def upgrade() -> None:
    _replace_constraints(NEW_TARGETS)


def downgrade() -> None:
    op.execute("DELETE FROM core.forecast_point WHERE target = 'external_load_distance'")
    op.execute("DELETE FROM core.forecast_backtest WHERE target = 'external_load_distance'")
    _replace_constraints(OLD_TARGETS)
