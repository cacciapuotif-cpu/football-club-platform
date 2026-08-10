"""Idempotent derived-score computation and RQ enqueue helpers.

All calculations use only pseudonymised ``core`` data. ACWR is deliberately
labelled as load-trend monitoring and must never be presented as injury risk.
"""

from __future__ import annotations

import logging
from datetime import date as Date
from datetime import timedelta
from decimal import Decimal
from statistics import mean, pstdev
from typing import Any, Protocol
from uuid import UUID

from sqlalchemy import Connection, create_engine, text
from sqlalchemy.engine import URL, make_url

from app.config import Settings, get_settings
from jobs.queue import get_queue

logger = logging.getLogger(__name__)

ACWR_DISCLAIMER = (
    "Monitoraggio del trend di carico; non e' una predizione ne' una stima "
    "del rischio di infortunio."
)
ACWR_INTERPRETATION = "load_trend_monitoring"
WELLNESS_BASELINE_MIN_OBSERVATIONS = 14
WELLNESS_BASELINE_MAX_OBSERVATIONS = 28
READINESS_BURN_IN_OBSERVATIONS = 28
ACUTE_EWMA_DAYS = 7
CHRONIC_EWMA_DAYS = 28


class EnqueueTarget(Protocol):
    def enqueue(self, function: Any, *args: Any, **kwargs: Any) -> Any: ...


def _sync_database_url(database_url: str) -> URL:
    return make_url(database_url).set(drivername="postgresql+psycopg")


def _as_uuid(value: UUID | str) -> UUID:
    return value if isinstance(value, UUID) else UUID(value)


def _as_date(value: Date | str) -> Date:
    return value if isinstance(value, Date) else Date.fromisoformat(value)


def _daily_srpe_loads(
    connection: Connection,
    athlete_id: UUID,
    through_date: Date,
) -> list[tuple[Date, Decimal]]:
    rows = connection.execute(
        text(
            """
            SELECT qr.session_date,
                   sum(ri.value_num * ws.duration_min) AS daily_load
            FROM core.questionnaire_response AS qr
            JOIN core.questionnaire AS questionnaire
              ON questionnaire.id = qr.questionnaire_id
             AND questionnaire.type = 'srpe'::core.questionnaire_type
            JOIN core.response_item AS ri
              ON ri.response_id = qr.id
            JOIN core.question AS question
              ON question.id = ri.question_id
             AND question.questionnaire_id = qr.questionnaire_id
             AND question.scale = 'cr10'::core.scale_type
            JOIN core.wearable_session AS ws
              ON ws.session_id = qr.session_id
             AND ws.athlete_id = qr.athlete_id
             AND ws.session_date = qr.session_date
            WHERE qr.athlete_id = :athlete_id
              AND qr.session_date <= :through_date
              AND ri.value_num IS NOT NULL
              AND ws.duration_min IS NOT NULL
            GROUP BY qr.session_date
            ORDER BY qr.session_date
            """
        ),
        {"athlete_id": athlete_id, "through_date": through_date},
    )
    return [(row.session_date, Decimal(row.daily_load)) for row in rows]


def _daily_wellness_indices(
    connection: Connection,
    athlete_id: UUID,
    through_date: Date,
) -> list[tuple[Date, Decimal]]:
    rows = connection.execute(
        text(
            """
            SELECT qr.session_date,
                   avg(
                     CASE
                       WHEN question.reverse_scored
                         AND question.min IS NOT NULL
                         AND question.max IS NOT NULL
                       THEN question.min + question.max - ri.value_num
                       WHEN NOT question.reverse_scored
                       THEN ri.value_num
                       ELSE NULL
                     END
                   ) AS wellness_index
            FROM core.questionnaire_response AS qr
            JOIN core.questionnaire AS questionnaire
              ON questionnaire.id = qr.questionnaire_id
             AND questionnaire.type = 'daily_wellness'::core.questionnaire_type
            JOIN core.response_item AS ri
              ON ri.response_id = qr.id
             AND ri.value_num IS NOT NULL
            JOIN core.question AS question
              ON question.id = ri.question_id
             AND question.questionnaire_id = qr.questionnaire_id
            WHERE qr.athlete_id = :athlete_id
              AND qr.session_date <= :through_date
            GROUP BY qr.session_date
            HAVING count(ri.value_num) > 0
            ORDER BY qr.session_date
            """
        ),
        {"athlete_id": athlete_id, "through_date": through_date},
    )
    return [
        (row.session_date, Decimal(row.wellness_index))
        for row in rows
        if row.wellness_index is not None
    ]


def _ewma(values: list[Decimal], days: int) -> Decimal | None:
    if not values:
        return None
    smoothing = Decimal(2) / Decimal(days + 1)
    current = values[0]
    for value in values[1:]:
        current = value * smoothing + current * (Decimal(1) - smoothing)
    return current


def _contiguous_load_suffix(
    daily_loads: list[tuple[Date, Decimal]],
    target_date: Date,
) -> list[Decimal]:
    """Return only consecutive observed days ending at target_date."""

    expected_date = target_date
    suffix: list[Decimal] = []
    for observed_date, value in reversed(daily_loads):
        if observed_date > expected_date:
            continue
        if observed_date != expected_date:
            break
        suffix.append(value)
        expected_date -= timedelta(days=1)
    suffix.reverse()
    return suffix


def _wellness_score(
    wellness_indices: list[tuple[Date, Decimal]],
    target_date: Date,
) -> tuple[Decimal | None, bool, Decimal | None]:
    by_date = dict(wellness_indices)
    current_index = by_date.get(target_date)
    if current_index is None:
        return None, False, None

    history = [
        value for observed_date, value in wellness_indices if observed_date < target_date
    ][-WELLNESS_BASELINE_MAX_OBSERVATIONS:]
    if len(history) < WELLNESS_BASELINE_MIN_OBSERVATIONS:
        # The schema has no separate raw-index column. While the baseline is
        # immature, value stores the observable index and baseline_ready=false.
        return current_index, False, current_index

    deviation = pstdev(history)
    if deviation == 0:
        return None, True, current_index
    return (current_index - mean(history)) / deviation, True, current_index


def _acwr(loads: list[Decimal]) -> Decimal | None:
    acute = _ewma(loads, ACUTE_EWMA_DAYS)
    chronic = _ewma(loads, CHRONIC_EWMA_DAYS)
    if acute is None or chronic is None or chronic == 0:
        return None
    return acute / chronic


def _readiness(
    wellness_z: Decimal | None,
    acwr_ewma: Decimal | None,
    load_observations: int,
) -> tuple[str | None, bool]:
    if load_observations < READINESS_BURN_IN_OBSERVATIONS:
        return "baseline", False
    if wellness_z is None or acwr_ewma is None:
        return None, True
    if wellness_z <= Decimal("-1.5") and acwr_ewma > Decimal("1.5"):
        return "red", True
    if wellness_z <= Decimal("-1") or not (
        Decimal("0.8") <= acwr_ewma <= Decimal("1.3")
    ):
        return "amber", True
    return "green", True


def _upsert_score(
    connection: Connection,
    *,
    athlete_id: UUID,
    target_date: Date,
    code: str,
    value: Decimal | None,
    readiness: str | None,
    baseline_ready: bool,
    pipeline_version: str,
) -> None:
    connection.execute(
        text(
            """
            INSERT INTO core.derived_score
              (athlete_id, date, code, value, readiness, baseline_ready,
               pipeline_version, computed_at)
            VALUES
              (:athlete_id, :target_date, CAST(:code AS core.score_code), :value,
               CAST(:readiness AS core.readiness), :baseline_ready,
               :pipeline_version, now())
            ON CONFLICT (athlete_id, date, code) DO UPDATE SET
              value = EXCLUDED.value,
              readiness = EXCLUDED.readiness,
              baseline_ready = EXCLUDED.baseline_ready,
              pipeline_version = EXCLUDED.pipeline_version,
              computed_at = now()
            """
        ),
        {
            "athlete_id": athlete_id,
            "target_date": target_date,
            "code": code,
            "value": value,
            "readiness": readiness,
            "baseline_ready": baseline_ready,
            "pipeline_version": pipeline_version,
        },
    )


def _compute_with_connection(
    connection: Connection,
    athlete_id: UUID,
    target_date: Date,
    pipeline_version: str,
) -> dict[str, Any]:
    daily_loads = _daily_srpe_loads(connection, athlete_id, target_date)
    loads_by_date = dict(daily_loads)
    target_load = loads_by_date.get(target_date)

    if target_load is None:
        connection.execute(
            text(
                """
                DELETE FROM core.derived_score
                WHERE athlete_id = :athlete_id
                  AND date = :target_date
                  AND code = 'srpe_load'::core.score_code
                """
            ),
            {"athlete_id": athlete_id, "target_date": target_date},
        )
    else:
        _upsert_score(
            connection,
            athlete_id=athlete_id,
            target_date=target_date,
            code="srpe_load",
            value=target_load,
            readiness=None,
            baseline_ready=True,
            pipeline_version=pipeline_version,
        )

    wellness_indices = _daily_wellness_indices(connection, athlete_id, target_date)
    wellness_value, wellness_ready, current_wellness_index = _wellness_score(
        wellness_indices,
        target_date,
    )
    _upsert_score(
        connection,
        athlete_id=athlete_id,
        target_date=target_date,
        code="wellness_z",
        value=wellness_value,
        readiness=None,
        baseline_ready=wellness_ready,
        pipeline_version=pipeline_version,
    )

    observed_loads = _contiguous_load_suffix(daily_loads, target_date)
    acwr_value = _acwr(observed_loads) if target_load is not None else None
    load_baseline_ready = len(observed_loads) >= READINESS_BURN_IN_OBSERVATIONS
    _upsert_score(
        connection,
        athlete_id=athlete_id,
        target_date=target_date,
        code="acwr_ewma",
        value=acwr_value,
        readiness=None,
        baseline_ready=load_baseline_ready,
        pipeline_version=pipeline_version,
    )

    readiness_value, readiness_ready = _readiness(
        wellness_value if wellness_ready else None,
        acwr_value,
        len(observed_loads),
    )
    _upsert_score(
        connection,
        athlete_id=athlete_id,
        target_date=target_date,
        code="readiness_flag",
        value=None,
        readiness=readiness_value,
        baseline_ready=readiness_ready,
        pipeline_version=pipeline_version,
    )

    return {
        "athlete_id": str(athlete_id),
        "date": target_date.isoformat(),
        "pipeline_version": pipeline_version,
        "scores": {
            "srpe_load": float(target_load) if target_load is not None else None,
            "wellness_z": (
                float(wellness_value)
                if wellness_ready and wellness_value is not None
                else None
            ),
            "wellness_index": (
                float(current_wellness_index)
                if current_wellness_index is not None
                else None
            ),
            "acwr_ewma": float(acwr_value) if acwr_value is not None else None,
            "readiness_flag": readiness_value,
        },
        "acwr": {
            "interpretation": ACWR_INTERPRETATION,
            "disclaimer": ACWR_DISCLAIMER,
        },
    }


def compute_derived_scores(
    athlete_id: UUID | str,
    date: Date | str,
    pipeline_version: str,
) -> dict[str, Any]:
    """Compute and atomically upsert scores for one athlete and logical date."""

    if not pipeline_version:
        raise ValueError("pipeline_version is required")
    resolved_athlete_id = _as_uuid(athlete_id)
    target_date = _as_date(date)
    settings = get_settings()
    engine = create_engine(
        _sync_database_url(settings.database_url),
        pool_pre_ping=True,
        hide_parameters=True,
    )
    try:
        with engine.begin() as connection:
            result = _compute_with_connection(
                connection,
                resolved_athlete_id,
                target_date,
                pipeline_version,
            )
    finally:
        engine.dispose()
    logger.info(
        "derived scores computed athlete_id=%s date=%s pipeline_version=%s",
        resolved_athlete_id,
        target_date,
        pipeline_version,
    )
    return result


def enqueue_wearable_session_scoring(
    queue: EnqueueTarget,
    athlete_id: UUID,
    session_date: Date,
    pipeline_version: str,
) -> Any:
    """Upload hook: enqueue scoring for the uploaded athlete/session date."""

    return queue.enqueue(
        compute_derived_scores,
        str(athlete_id),
        session_date.isoformat(),
        pipeline_version,
    )


def enqueue_recent_recovery(
    window_days: int | None = None,
    pipeline_version: str | None = None,
) -> int:
    """Nightly RQ job that re-enqueues recent wearable/response dates."""

    settings: Settings = get_settings()
    days = window_days or settings.scoring_recovery_days
    version = pipeline_version or settings.pipeline_version
    if days < 1:
        raise ValueError("window_days must be positive")

    engine = create_engine(
        _sync_database_url(settings.database_url),
        pool_pre_ping=True,
        hide_parameters=True,
    )
    try:
        with engine.connect() as connection:
            targets = connection.execute(
                text(
                    """
                    SELECT athlete_id, target_date
                    FROM (
                      SELECT athlete_id, session_date AS target_date
                      FROM core.wearable_session
                      WHERE session_date BETWEEN current_date - (:days - 1)
                                             AND current_date
                      UNION
                      SELECT athlete_id, session_date AS target_date
                      FROM core.questionnaire_response
                      WHERE session_date BETWEEN current_date - (:days - 1)
                                             AND current_date
                    ) AS recent_targets
                    ORDER BY target_date, athlete_id
                    """
                ),
                {"days": days},
            ).all()
    finally:
        engine.dispose()

    queue = get_queue(settings)
    for target in targets:
        enqueue_wearable_session_scoring(
            queue,
            target.athlete_id,
            target.target_date,
            version,
        )
    logger.info(
        "nightly scoring recovery enqueued targets=%d window_days=%d pipeline_version=%s",
        len(targets),
        days,
        version,
    )
    return len(targets)
