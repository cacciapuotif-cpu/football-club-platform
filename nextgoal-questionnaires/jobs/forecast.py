"""Conservative backtest for measured external-distance load.

The job evaluates a simple rolling-median candidate.  It deliberately cannot
validate or emit future points until a future session calendar is available;
forecasting an arbitrary calendar day would manufacture a sporting event.
"""

from __future__ import annotations

import json
from collections import defaultdict
from decimal import Decimal
from statistics import median
from uuid import UUID

from sqlalchemy import create_engine, text

from app.config import Settings, get_settings
from jobs.scoring import _sync_database_url

TARGET = "external_load_distance"
MODEL = "rolling-median-14-v1"
MIN_HISTORY = 14
MIN_VALIDATION_POINTS = 100
MAX_NORMALIZED_MAE = Decimal("0.25")


def _backtest_metrics(by_athlete: dict[UUID, list[Decimal]]) -> dict[str, object]:
    absolute_error = Decimal(0)
    absolute_actual = Decimal(0)
    validation_points = 0
    eligible_athletes = 0
    for values in by_athlete.values():
        if len(values) <= MIN_HISTORY:
            continue
        eligible_athletes += 1
        for index in range(MIN_HISTORY, len(values)):
            predicted = Decimal(str(median(values[index - MIN_HISTORY:index])))
            actual = values[index]
            absolute_error += abs(actual - predicted)
            absolute_actual += abs(actual)
            validation_points += 1

    normalized_mae = absolute_error / absolute_actual if absolute_actual else None
    statistical_threshold_passed = bool(
        validation_points >= MIN_VALIDATION_POINTS
        and normalized_mae is not None
        and normalized_mae <= MAX_NORMALIZED_MAE
    )
    return {
        "validation_points": validation_points,
        "eligible_athletes": eligible_athletes,
        "normalized_mae": float(normalized_mae) if normalized_mae is not None else None,
        "maximum_normalized_mae": float(MAX_NORMALIZED_MAE),
        "statistical_threshold_passed": statistical_threshold_passed,
        "future_session_calendar_available": False,
        "blocked_reason": "future_session_calendar_missing",
    }


def compute_external_load_backtest(settings: Settings | None = None) -> dict[str, object]:
    resolved = settings or get_settings()
    engine = create_engine(_sync_database_url(resolved.database_url))
    with engine.begin() as connection:
        rows = connection.execute(
            text(
                """
                SELECT athlete_id, session_date, sum(total_distance) AS value
                FROM core.wearable_session
                WHERE total_distance IS NOT NULL
                GROUP BY athlete_id, session_date
                ORDER BY athlete_id, session_date
                """
            )
        ).all()
        by_athlete: dict[UUID, list[Decimal]] = defaultdict(list)
        for row in rows:
            by_athlete[row.athlete_id].append(Decimal(row.value))

        metrics = _backtest_metrics(by_athlete)
        # There is no future session calendar in the producer contract. Even a
        # statistically adequate candidate therefore remains unvalidated and
        # no forecast point is emitted.
        connection.execute(
            text(
                """
                INSERT INTO core.forecast_backtest (target, model, passed, metrics)
                VALUES (:target, :model, false, CAST(:metrics AS jsonb))
                """
            ),
            {
                "target": TARGET,
                "model": MODEL,
                "metrics": json.dumps(metrics),
            },
        )
    return {"target": TARGET, "model": MODEL, "passed": False, **metrics}
