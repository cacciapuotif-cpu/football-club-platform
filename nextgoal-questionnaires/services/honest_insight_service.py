"""Conservative, pseudonymous read models for the NextGoal 2.0 BFF.

This module deliberately exposes no predictive point until a separately
validated forecast model exists. Baselines and insight admission are computed
server-side so clients cannot manufacture or relax the gate.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from statistics import mean, pstdev
from typing import Literal
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

BASELINE_MAX_OBSERVATIONS = 28
BASELINE_MIN_OBSERVATIONS = 14
READINESS_OBSERVATIONS = 28
INSIGHT_WINDOW_DAYS = 14
INSIGHT_WINDOW_MIN_OBSERVATIONS = 10
INSIGHT_RECENT_DAYS = 5
INSIGHT_MIN_SUSTAINED_DAYS = 3
INSIGHT_Z_THRESHOLD = Decimal("1.0")
INSIGHT_DIVERGENCE_THRESHOLD = Decimal("1.5")
INSIGHT_MAX_CARDS_PER_ATHLETE = 2
INSIGHT_MAX_FEED_CARDS = 10

MetricCode = str
MetricVsNormal = Literal["below", "within", "above"]
ForecastTarget = Literal[
    "readiness",
    "wellness_index",
    "srpe_load",
    "acwr_ewma",
    "external_load_distance",
]


@dataclass(frozen=True, slots=True)
class MetricSnapshot:
    code: MetricCode
    current: float | None
    baseline_mean: float | None
    baseline_sd: float | None
    z: float | None
    vs_normal: MetricVsNormal | None
    baseline_ready: bool


@dataclass(frozen=True, slots=True)
class ReadinessFactor:
    code: str
    direction: Literal["below", "normal", "above"]
    vs_baseline: float


@dataclass(frozen=True, slots=True)
class ReadinessResult:
    athlete_id: UUID
    as_of: date
    state: Literal[
        "green",
        "amber",
        "red",
        "baseline",
        "insufficient_data",
    ]
    baseline_ready: bool
    days_remaining: int | None
    factors: list[ReadinessFactor]
    metrics: list[MetricSnapshot]


@dataclass(frozen=True, slots=True)
class ForecastResult:
    target: ForecastTarget
    model: str | None
    status: Literal["validated", "unvalidated", "baseline"]
    days_remaining: int | None
    points: list[dict[str, object]]


@dataclass(frozen=True, slots=True)
class InsightCardResult:
    athlete_id: UUID
    headline: str
    overlay: dict[str, object]


@dataclass(frozen=True, slots=True)
class _InsightCandidate:
    athlete_id: UUID
    kind: str
    effect: float
    headline: str
    overlay: dict[str, object]


@dataclass(frozen=True, slots=True)
class InsightFeedResult:
    cold_start: bool
    days_remaining: int | None
    cards: list[InsightCardResult]
    evaluated_athlete_ids: list[UUID]


@dataclass(frozen=True, slots=True)
class DispatchSummaryResult:
    window: str
    sent: int
    delivered: int | None
    opted_out: int
    failed: int
    responded: int
    response_rate: float | None
    unattributed: int


def _direction(z_value: Decimal | None) -> MetricVsNormal | None:
    if z_value is None:
        return None
    if z_value <= Decimal("-0.5"):
        return "below"
    if z_value >= Decimal("0.5"):
        return "above"
    return "within"


def _snapshot(
    code: MetricCode,
    rows: list[tuple[date, Decimal]],
    as_of: date,
) -> MetricSnapshot:
    by_date = dict(rows)
    current = by_date.get(as_of)
    history = [value for observed, value in rows if observed < as_of][
        -BASELINE_MAX_OBSERVATIONS:
    ]
    baseline_ready = len(history) >= BASELINE_MIN_OBSERVATIONS
    if not baseline_ready:
        return MetricSnapshot(
            code,
            float(current) if current is not None else None,
            None,
            None,
            None,
            None,
            False,
        )

    baseline_mean = Decimal(str(mean(history)))
    baseline_sd = Decimal(str(pstdev(history)))
    z_value = None
    vs_normal: MetricVsNormal | None = None
    if current is not None:
        if baseline_sd == 0:
            # A mature but constant baseline has no meaningful z-score.  It is
            # still honest to describe the observed value as within that
            # constant normal instead of inventing dispersion.
            vs_normal = "within"
        else:
            z_value = (current - baseline_mean) / baseline_sd
            vs_normal = _direction(z_value)
    return MetricSnapshot(
        code=code,
        current=round(float(current), 4) if current is not None else None,
        baseline_mean=round(float(baseline_mean), 4),
        baseline_sd=round(float(baseline_sd), 4),
        z=round(float(z_value), 4) if z_value is not None else None,
        vs_normal=vs_normal,
        baseline_ready=True,
    )


async def _athlete_exists(session: AsyncSession, athlete_id: UUID) -> bool:
    return bool(
        (
            await session.execute(
                text(
                    "SELECT EXISTS (SELECT 1 FROM core.athlete "
                    "WHERE athlete_id = :athlete_id)"
                ),
                {"athlete_id": athlete_id},
            )
        ).scalar_one()
    )


async def _daily_wellness(
    session: AsyncSession,
    athlete_id: UUID,
    as_of: date,
) -> list[tuple[date, Decimal]]:
    rows = (
        await session.execute(
            text(
                """
                SELECT qr.session_date,
                       avg(
                         CASE
                           WHEN question.reverse_scored
                             AND question.min IS NOT NULL
                             AND question.max IS NOT NULL
                           THEN question.min + question.max - item.value_num
                           WHEN NOT question.reverse_scored THEN item.value_num
                           ELSE NULL
                         END
                       ) AS value
                FROM core.questionnaire_response AS qr
                JOIN core.questionnaire AS questionnaire
                  ON questionnaire.id = qr.questionnaire_id
                 AND questionnaire.type = 'daily_wellness'::core.questionnaire_type
                JOIN core.response_item AS item
                  ON item.response_id = qr.id AND item.value_num IS NOT NULL
                JOIN core.question AS question
                  ON question.id = item.question_id
                 AND question.questionnaire_id = qr.questionnaire_id
                WHERE qr.athlete_id = :athlete_id
                  AND qr.session_date <= :as_of
                GROUP BY qr.session_date
                HAVING count(item.value_num) > 0
                ORDER BY qr.session_date
                """
            ),
            {"athlete_id": athlete_id, "as_of": as_of},
        )
    ).all()
    return [(row.session_date, Decimal(row.value)) for row in rows if row.value is not None]


async def _daily_srpe(
    session: AsyncSession,
    athlete_id: UUID,
    as_of: date,
) -> list[tuple[date, Decimal]]:
    rows = (
        await session.execute(
            text(
                """
                SELECT qr.session_date,
                       sum(item.value_num * wearable.duration_min) AS value
                FROM core.questionnaire_response AS qr
                JOIN core.questionnaire AS questionnaire
                  ON questionnaire.id = qr.questionnaire_id
                 AND questionnaire.type = 'srpe'::core.questionnaire_type
                JOIN core.response_item AS item
                  ON item.response_id = qr.id AND item.value_num IS NOT NULL
                JOIN core.question AS question
                  ON question.id = item.question_id
                 AND question.questionnaire_id = qr.questionnaire_id
                 AND question.scale = 'cr10'::core.scale_type
                JOIN core.wearable_session AS wearable
                  ON wearable.session_id = qr.session_id
                 AND wearable.athlete_id = qr.athlete_id
                 AND wearable.session_date = qr.session_date
                WHERE qr.athlete_id = :athlete_id
                  AND qr.session_date <= :as_of
                  AND wearable.duration_min IS NOT NULL
                GROUP BY qr.session_date
                ORDER BY qr.session_date
                """
            ),
            {"athlete_id": athlete_id, "as_of": as_of},
        )
    ).all()
    return [(row.session_date, Decimal(row.value)) for row in rows if row.value is not None]


async def _daily_sprint(
    session: AsyncSession,
    athlete_id: UUID,
    as_of: date,
) -> list[tuple[date, Decimal]]:
    rows = (
        await session.execute(
            text(
                """
                SELECT session_date, sum(sprint_distance) AS value
                FROM core.wearable_session
                WHERE athlete_id = :athlete_id
                  AND session_date <= :as_of
                  AND sprint_distance IS NOT NULL
                GROUP BY session_date
                ORDER BY session_date
                """
            ),
            {"athlete_id": athlete_id, "as_of": as_of},
        )
    ).all()
    return [(row.session_date, Decimal(row.value)) for row in rows if row.value is not None]


async def _daily_external_load(
    session: AsyncSession,
    athlete_id: UUID,
    as_of: date,
) -> list[tuple[date, Decimal]]:
    """Measured external distance; never substitute a subjective or fabricated value.

    Playermaker exports do not contain a vendor-neutral ``player_load`` value.
    Total distance is therefore exposed under its own explicit metric code and
    unit instead of being relabelled as sRPE or a proprietary load score.
    """

    rows = (
        await session.execute(
            text(
                """
                SELECT session_date, sum(total_distance) AS value
                FROM core.wearable_session
                WHERE athlete_id = :athlete_id
                  AND session_date <= :as_of
                  AND total_distance IS NOT NULL
                GROUP BY session_date
                ORDER BY session_date
                """
            ),
            {"athlete_id": athlete_id, "as_of": as_of},
        )
    ).all()
    return [(row.session_date, Decimal(row.value)) for row in rows if row.value is not None]


async def _daily_wellness_components(
    session: AsyncSession,
    athlete_id: UUID,
    as_of: date,
) -> dict[str, list[tuple[date, Decimal]]]:
    rows = (
        await session.execute(
            text(
                """
                SELECT question.code, qr.session_date,
                       avg(
                         CASE
                           WHEN question.reverse_scored
                             AND question.min IS NOT NULL
                             AND question.max IS NOT NULL
                           THEN question.min + question.max - item.value_num
                           WHEN NOT question.reverse_scored THEN item.value_num
                           ELSE NULL
                         END
                       ) AS value
                FROM core.questionnaire_response AS qr
                JOIN core.questionnaire AS questionnaire
                  ON questionnaire.id = qr.questionnaire_id
                 AND questionnaire.type = 'daily_wellness'::core.questionnaire_type
                JOIN core.response_item AS item
                  ON item.response_id = qr.id AND item.value_num IS NOT NULL
                JOIN core.question AS question
                  ON question.id = item.question_id
                 AND question.questionnaire_id = qr.questionnaire_id
                WHERE qr.athlete_id = :athlete_id
                  AND qr.session_date <= :as_of
                GROUP BY question.code, qr.session_date
                ORDER BY question.code, qr.session_date
                """
            ),
            {"athlete_id": athlete_id, "as_of": as_of},
        )
    ).all()
    by_component: dict[str, list[tuple[date, Decimal]]] = {}
    for row in rows:
        if row.value is not None:
            by_component.setdefault(str(row.code), []).append(
                (row.session_date, Decimal(row.value))
            )
    return by_component


async def _derived_series(
    session: AsyncSession,
    athlete_id: UUID,
    as_of: date,
    code: str,
) -> list[tuple[date, Decimal]]:
    rows = (
        await session.execute(
            text(
                """
                SELECT date, value
                FROM core.derived_score
                WHERE athlete_id = :athlete_id
                  AND code = CAST(:code AS core.score_code)
                  AND date <= :as_of
                  AND value IS NOT NULL
                ORDER BY date
                """
            ),
            {"athlete_id": athlete_id, "as_of": as_of, "code": code},
        )
    ).all()
    return [(row.date, Decimal(row.value)) for row in rows]


async def _latest_derived_baseline_ready(
    session: AsyncSession,
    athlete_id: UUID,
    as_of: date,
    code: str,
) -> bool:
    row = (
        await session.execute(
            text(
                """
                SELECT baseline_ready
                FROM core.derived_score
                WHERE athlete_id = :athlete_id
                  AND code = CAST(:code AS core.score_code)
                  AND date <= :as_of
                ORDER BY date DESC
                LIMIT 1
                """
            ),
            {"athlete_id": athlete_id, "as_of": as_of, "code": code},
        )
    ).scalar_one_or_none()
    return bool(row)


def _contiguous_observations(rows: list[tuple[date, Decimal]], as_of: date) -> int:
    expected = as_of
    count = 0
    for observed, _value in reversed(rows):
        if observed > expected:
            continue
        if observed != expected:
            break
        count += 1
        expected -= timedelta(days=1)
    return count


async def metric_snapshots(
    session: AsyncSession,
    athlete_id: UUID,
    as_of: date,
) -> list[MetricSnapshot]:
    wellness = await _daily_wellness(session, athlete_id, as_of)
    srpe = await _daily_srpe(session, athlete_id, as_of)
    external_load = await _daily_external_load(session, athlete_id, as_of)
    sprint = await _daily_sprint(session, athlete_id, as_of)
    acwr = await _derived_series(session, athlete_id, as_of, "acwr_ewma")
    components = await _daily_wellness_components(session, athlete_id, as_of)
    core_metrics = [
        _snapshot("wellness_index", wellness, as_of),
        _snapshot("srpe_load", srpe, as_of),
        _snapshot("external_load_distance", external_load, as_of),
        _snapshot("sprint_distance", sprint, as_of),
        _snapshot("acwr_ewma", acwr, as_of),
    ]
    component_metrics = [
        _snapshot(component_code, rows, as_of)
        for component_code, rows in sorted(components.items())
    ]
    return [*core_metrics, *component_metrics]


async def readiness_for_athlete(
    session: AsyncSession,
    athlete_id: UUID,
    as_of: date,
) -> ReadinessResult | None:
    if not await _athlete_exists(session, athlete_id):
        return None

    wellness_rows = await _daily_wellness(session, athlete_id, as_of)
    srpe_rows = await _daily_srpe(session, athlete_id, as_of)
    metrics = await metric_snapshots(session, athlete_id, as_of)
    readiness_row = (
        await session.execute(
            text(
                """
                SELECT readiness::text AS readiness, baseline_ready
                FROM core.derived_score
                WHERE athlete_id = :athlete_id
                  AND date = :as_of
                  AND code = 'readiness_flag'::core.score_code
                """
            ),
            {"athlete_id": athlete_id, "as_of": as_of},
        )
    ).mappings().one_or_none()

    contiguous_load = _contiguous_observations(srpe_rows, as_of)
    wellness_history = sum(1 for observed, _value in wellness_rows if observed < as_of)
    derived_baseline_ready = bool(readiness_row and readiness_row["baseline_ready"])
    baseline_ready = (
        derived_baseline_ready
        and contiguous_load >= READINESS_OBSERVATIONS
        and wellness_history >= BASELINE_MIN_OBSERVATIONS
    )

    has_current_data = any(metric.current is not None for metric in metrics)
    raw_state = readiness_row["readiness"] if readiness_row else None
    if baseline_ready and raw_state in {"green", "amber", "red"}:
        state = raw_state
        days_remaining = None
    elif not has_current_data:
        state = "insufficient_data"
        days_remaining = None
    elif not baseline_ready or raw_state == "baseline":
        state = "baseline"
        days_remaining = max(
            0,
            READINESS_OBSERVATIONS - contiguous_load,
            BASELINE_MIN_OBSERVATIONS - wellness_history,
        )
    else:
        state = "insufficient_data"
        days_remaining = None

    factor_codes = {"wellness_index", "srpe_load", "sprint_distance", "acwr_ewma"}
    factors = [
        ReadinessFactor(
            code="wellness_z" if metric.code == "wellness_index" else metric.code,
            direction="normal" if metric.vs_normal == "within" else metric.vs_normal,
            vs_baseline=metric.z,
        )
        for metric in metrics
        if metric.code in factor_codes
        and metric.baseline_ready
        and metric.current is not None
        and metric.z is not None
        and metric.vs_normal is not None
        and metric.vs_normal != "within"
    ]
    return ReadinessResult(
        athlete_id=athlete_id,
        as_of=as_of,
        state=state,
        baseline_ready=baseline_ready,
        days_remaining=days_remaining,
        factors=factors,
        metrics=metrics,
    )


async def forecast_for_athlete(
    session: AsyncSession,
    athlete_id: UUID,
    target: ForecastTarget,
    as_of: date,
) -> ForecastResult | None:
    readiness = await readiness_for_athlete(session, athlete_id, as_of)
    if readiness is None:
        return None
    metric_by_code = {metric.code: metric for metric in readiness.metrics}
    target_ready = (
        readiness.baseline_ready
        if target == "readiness"
        else metric_by_code[target].baseline_ready
    )
    if not target_ready:
        if target == "readiness":
            wellness_rows = await _daily_wellness(session, athlete_id, as_of)
            srpe_rows = await _daily_srpe(session, athlete_id, as_of)
            baseline_days_remaining = max(
                0,
                READINESS_OBSERVATIONS
                - _contiguous_observations(srpe_rows, as_of),
                BASELINE_MIN_OBSERVATIONS
                - sum(1 for observed, _value in wellness_rows if observed < as_of),
            )
        else:
            if target == "wellness_index":
                target_rows = await _daily_wellness(session, athlete_id, as_of)
            elif target == "srpe_load":
                target_rows = await _daily_srpe(session, athlete_id, as_of)
            elif target == "external_load_distance":
                target_rows = await _daily_external_load(session, athlete_id, as_of)
            else:
                target_rows = await _derived_series(session, athlete_id, as_of, target)
            baseline_days_remaining = max(
                0,
                BASELINE_MIN_OBSERVATIONS
                - sum(1 for observed, _value in target_rows if observed < as_of),
            )
        return ForecastResult(
            target=target,
            model=None,
            status="baseline",
            days_remaining=baseline_days_remaining,
            points=[],
        )

    # The most recently computed backtest for the target is authoritative.
    # `forecast_validation` itself keeps only the latest result per model; this
    # second ordering resolves a target that has multiple model candidates.
    validation = (
        await session.execute(
            text(
                """
                SELECT model, passed, as_of
                FROM core.forecast_validation
                WHERE target = :target
                ORDER BY as_of DESC, model
                LIMIT 1
                """
            ),
            {"target": target},
        )
    ).mappings().one_or_none()
    if validation is None or not validation["passed"]:
        return ForecastResult(
            target=target,
            model=validation["model"] if validation else None,
            status="unvalidated",
            days_remaining=None,
            points=[],
        )

    rows = (
        await session.execute(
            text(
                """
                SELECT horizon_date, point, lower, upper
                FROM core.forecast_point
                WHERE athlete_id = :athlete_id
                  AND target = :target
                  AND model = :model
                  AND horizon_date > :as_of
                  AND generated_at < CAST(:as_of AS date) + INTERVAL '1 day'
                  AND generated_at = (
                    SELECT max(candidate.generated_at)
                    FROM core.forecast_point AS candidate
                    WHERE candidate.athlete_id = :athlete_id
                      AND candidate.target = :target
                      AND candidate.model = :model
                      AND candidate.generated_at
                          < CAST(:as_of AS date) + INTERVAL '1 day'
                  )
                ORDER BY horizon_date
                """
            ),
            {
                "athlete_id": athlete_id,
                "target": target,
                "model": validation["model"],
                "as_of": as_of,
            },
        )
    ).mappings().all()
    return ForecastResult(
        target=target,
        model=validation["model"],
        status="validated",
        days_remaining=None,
        points=[
            {
                "horizon_date": row["horizon_date"],
                "point": float(row["point"]),
                "lower": float(row["lower"]),
                "upper": float(row["upper"]),
            }
            for row in rows
        ],
    )


def _dated_values(rows: list[tuple[date, Decimal]]) -> dict[date, Decimal]:
    return dict(rows)


def _observation_count(
    rows: list[tuple[date, Decimal]],
    *,
    through: date,
) -> int:
    return len({observed for observed, _value in rows if observed <= through})


def _rolling_z_points(
    rows: list[tuple[date, Decimal]],
    as_of: date,
    minimum_baseline: int,
) -> dict[date, Decimal]:
    """Compute display/gate values from prior observations only, server-side."""

    by_date = _dated_values(rows)
    window_start = as_of - timedelta(days=INSIGHT_WINDOW_DAYS - 1)
    points: dict[date, Decimal] = {}
    for observed in sorted(day for day in by_date if window_start <= day <= as_of):
        history = [
            value for day, value in rows if day < observed
        ][-BASELINE_MAX_OBSERVATIONS:]
        if len(history) < minimum_baseline:
            continue
        deviation = Decimal(str(pstdev(history)))
        if deviation == 0:
            continue
        baseline = Decimal(str(mean(history)))
        points[observed] = (by_date[observed] - baseline) / deviation
    return points


def _paired_window(
    first: dict[date, Decimal],
    second: dict[date, Decimal],
    as_of: date,
) -> list[date]:
    start = as_of - timedelta(days=INSIGHT_WINDOW_DAYS - 1)
    return sorted(day for day in first.keys() & second.keys() if start <= day <= as_of)


def _sustained_dates(
    first: dict[date, Decimal],
    second: dict[date, Decimal],
    as_of: date,
    predicate,
) -> list[date]:
    paired = _paired_window(first, second, as_of)
    if len(paired) < INSIGHT_WINDOW_MIN_OBSERVATIONS:
        return []
    recent_start = as_of - timedelta(days=INSIGHT_RECENT_DAYS - 1)
    triggered = [
        day
        for day in paired
        if day >= recent_start and predicate(first[day], second[day])
    ]
    return triggered if len(triggered) >= INSIGHT_MIN_SUSTAINED_DAYS else []


def _overlay(
    first_code: str,
    first_label: str,
    first: dict[date, Decimal],
    second_code: str,
    second_label: str,
    second: dict[date, Decimal],
    as_of: date,
) -> dict[str, object]:
    start = as_of - timedelta(days=INSIGHT_WINDOW_DAYS - 1)

    def points(values: dict[date, Decimal]) -> list[dict[str, object]]:
        return [
            {"date": day.isoformat(), "value": round(float(values[day]), 4)}
            for day in sorted(values)
            if start <= day <= as_of
        ]

    return {
        "unit": "z_score",
        "series": [
            {"code": first_code, "label": first_label, "points": points(first)},
            {"code": second_code, "label": second_label, "points": points(second)},
        ],
    }


def _component_label(code: str) -> str:
    labels = {
        "sleep": "Sonno",
        "sleep_quality": "Sonno",
        "energy": "Energia",
        "fatigue": "Recupero dalla fatica",
        "stress": "Stress",
        "soreness": "Indolenzimento",
        "mood": "Umore",
    }
    return labels.get(code.casefold(), code.replace("_", " ").capitalize())


def _candidate_external_wellness(
    athlete_id: UUID,
    external_z: dict[date, Decimal],
    wellness_z: dict[date, Decimal],
    as_of: date,
) -> _InsightCandidate | None:
    triggered = _sustained_dates(
        external_z,
        wellness_z,
        as_of,
        lambda external, wellness: (
            external >= INSIGHT_Z_THRESHOLD and wellness <= -INSIGHT_Z_THRESHOLD
        ),
    )
    if not triggered:
        return None
    effect = mean(
        min(external_z[day], abs(wellness_z[day])) for day in triggered
    )
    return _InsightCandidate(
        athlete_id=athlete_id,
        kind="external_load_wellness",
        effect=float(effect),
        headline=(
            "Carico esterno sopra il suo normale si accompagna a wellness "
            "sotto il suo normale — vale un check"
        ),
        overlay=_overlay(
            "external_load_z",
            "Carico esterno",
            external_z,
            "wellness_z",
            "Wellness",
            wellness_z,
            as_of,
        ),
    )


def _candidate_wellness_component(
    athlete_id: UUID,
    component_code: str,
    component_z: dict[date, Decimal],
    as_of: date,
) -> _InsightCandidate | None:
    baseline = {day: Decimal("0") for day in component_z}
    triggered = _sustained_dates(
        component_z,
        baseline,
        as_of,
        lambda component, _baseline: component <= -INSIGHT_Z_THRESHOLD,
    )
    if not triggered:
        return None
    label = _component_label(component_code)
    return _InsightCandidate(
        athlete_id=athlete_id,
        kind=f"wellness_component:{component_code}",
        effect=float(mean(abs(component_z[day]) for day in triggered)),
        headline=f"{label} sotto il suo normale da più giorni — vale un check",
        overlay=_overlay(
            f"wellness_{component_code}_z",
            label,
            component_z,
            "individual_baseline",
            "Baseline individuale",
            baseline,
            as_of,
        ),
    )


def _candidate_internal_external(
    athlete_id: UUID,
    internal_z: dict[date, Decimal],
    external_z: dict[date, Decimal],
    as_of: date,
) -> _InsightCandidate | None:
    triggered = _sustained_dates(
        internal_z,
        external_z,
        as_of,
        lambda internal, external: (
            abs(internal - external) >= INSIGHT_DIVERGENCE_THRESHOLD
        ),
    )
    if not triggered:
        return None
    difference = mean(internal_z[day] - external_z[day] for day in triggered)
    if difference > 0:
        headline = (
            "Carico percepito sopra il suo normale mentre il carico esterno "
            "resta più basso — vale un check"
        )
    else:
        headline = (
            "Carico esterno sopra il suo normale mentre il carico percepito "
            "resta più basso — vale un check"
        )
    return _InsightCandidate(
        athlete_id=athlete_id,
        kind="internal_external_divergence",
        effect=float(mean(abs(internal_z[day] - external_z[day]) for day in triggered)),
        headline=headline,
        overlay=_overlay(
            "srpe_load_z",
            "Carico percepito (sRPE)",
            internal_z,
            "external_load_z",
            "Carico esterno",
            external_z,
            as_of,
        ),
    )


def _candidate_acwr_wellness(
    athlete_id: UUID,
    acwr_z: dict[date, Decimal],
    wellness_z: dict[date, Decimal],
    as_of: date,
) -> _InsightCandidate | None:
    triggered = _sustained_dates(
        acwr_z,
        wellness_z,
        as_of,
        lambda load, wellness: (
            load >= INSIGHT_Z_THRESHOLD and wellness <= -INSIGHT_Z_THRESHOLD
        ),
    )
    if not triggered:
        return None
    return _InsightCandidate(
        athlete_id=athlete_id,
        kind="acwr_wellness",
        effect=float(
            mean(min(acwr_z[day], abs(wellness_z[day])) for day in triggered)
        ),
        headline="ACWR in salita si accompagna a wellness in calo — vale un check",
        overlay=_overlay(
            "acwr_z",
            "ACWR rispetto al suo normale",
            acwr_z,
            "wellness_z",
            "Wellness",
            wellness_z,
            as_of,
        ),
    )


async def insight_feed(
    session: AsyncSession,
    team_id: UUID,
    as_of: date,
) -> InsightFeedResult:
    athlete_ids = list(
        (
            await session.execute(
                text(
                    """
                    SELECT athlete_id
                    FROM core.athlete
                    WHERE team_id = :team_id AND active
                    ORDER BY athlete_id
                    """
                ),
                {"team_id": team_id},
            )
        ).scalars()
    )
    if not athlete_ids:
        return InsightFeedResult(True, READINESS_OBSERVATIONS, [], [])

    all_candidates: list[_InsightCandidate] = []
    ready_ids: list[UUID] = []
    days_remaining_values: list[int] = []
    for athlete_id in athlete_ids:
        wellness = await _daily_wellness(session, athlete_id, as_of)
        internal = await _daily_srpe(session, athlete_id, as_of)
        external = await _daily_external_load(session, athlete_id, as_of)
        acwr_rows = await _derived_series(session, athlete_id, as_of, "acwr_ewma")
        components = await _daily_wellness_components(session, athlete_id, as_of)

        wellness_observations = _observation_count(
            wellness,
            through=as_of - timedelta(days=1),
        )
        internal_observations = _observation_count(internal, through=as_of)
        readiness_baseline_ready = (
            wellness_observations >= BASELINE_MIN_OBSERVATIONS
            and internal_observations >= READINESS_OBSERVATIONS
        )
        if readiness_baseline_ready:
            ready_ids.append(athlete_id)
        else:
            days_remaining_values.append(
                max(
                    0,
                    BASELINE_MIN_OBSERVATIONS - wellness_observations,
                    READINESS_OBSERVATIONS - internal_observations,
                )
            )

        wellness_z = _rolling_z_points(
            wellness,
            as_of,
            BASELINE_MIN_OBSERVATIONS,
        )
        internal_z = _rolling_z_points(
            internal,
            as_of,
            READINESS_OBSERVATIONS,
        )
        external_z = _rolling_z_points(
            external,
            as_of,
            READINESS_OBSERVATIONS,
        )

        athlete_candidates: list[_InsightCandidate] = []
        if (
            _observation_count(external, through=as_of - timedelta(days=1))
            >= READINESS_OBSERVATIONS
        ):
            external_wellness = _candidate_external_wellness(
                athlete_id,
                external_z,
                wellness_z,
                as_of,
            )
            if external_wellness:
                athlete_candidates.append(external_wellness)

        for component_code, component_rows in components.items():
            if (
                _observation_count(
                    component_rows,
                    through=as_of - timedelta(days=1),
                )
                < BASELINE_MIN_OBSERVATIONS
            ):
                continue
            component = _candidate_wellness_component(
                athlete_id,
                component_code,
                _rolling_z_points(
                    component_rows,
                    as_of,
                    BASELINE_MIN_OBSERVATIONS,
                ),
                as_of,
            )
            if component:
                athlete_candidates.append(component)

        if (
            _observation_count(internal, through=as_of - timedelta(days=1))
            >= READINESS_OBSERVATIONS
            and _observation_count(external, through=as_of - timedelta(days=1))
            >= READINESS_OBSERVATIONS
        ):
            internal_external = _candidate_internal_external(
                athlete_id,
                internal_z,
                external_z,
                as_of,
            )
            if internal_external:
                athlete_candidates.append(internal_external)

        if (
            _observation_count(acwr_rows, through=as_of - timedelta(days=1))
            >= READINESS_OBSERVATIONS
            and await _latest_derived_baseline_ready(
                session,
                athlete_id,
                as_of,
                "acwr_ewma",
            )
        ):
            acwr_wellness = _candidate_acwr_wellness(
                athlete_id,
                _rolling_z_points(
                    acwr_rows,
                    as_of,
                    READINESS_OBSERVATIONS,
                ),
                wellness_z,
                as_of,
            )
            if acwr_wellness:
                athlete_candidates.append(acwr_wellness)

        athlete_candidates.sort(key=lambda item: (-item.effect, item.kind))
        all_candidates.extend(athlete_candidates[:INSIGHT_MAX_CARDS_PER_ATHLETE])

    all_candidates.sort(
        key=lambda item: (-item.effect, str(item.athlete_id), item.kind)
    )
    admitted = all_candidates[:INSIGHT_MAX_FEED_CARDS]
    cold_start = not ready_ids
    return InsightFeedResult(
        cold_start=cold_start,
        days_remaining=(
            min(days_remaining_values)
            if cold_start and days_remaining_values
            else (READINESS_OBSERVATIONS if cold_start else None)
        ),
        cards=[
            InsightCardResult(
                athlete_id=item.athlete_id,
                headline=item.headline,
                overlay=item.overlay,
            )
            for item in admitted
        ],
        evaluated_athlete_ids=athlete_ids,
    )


async def dispatch_summary(
    session: AsyncSession,
    team_id: UUID,
    window: str,
    days: int,
) -> DispatchSummaryResult:
    since = datetime.now(UTC) - timedelta(days=days)
    result = (
        await session.execute(
            text(
                """
                WITH targets AS (
                  SELECT log.athlete_id, log.questionnaire_id,
                         log.session_date,
                         bool_or(log.status = 'sent'::core.dispatch_status) AS sent,
                         bool_or(log.status = 'failed'::core.dispatch_status) AS failed,
                         bool_or(log.status = 'opted_out'::core.dispatch_status) AS opted_out
                  FROM core.whatsapp_dispatch_log AS log
                  JOIN core.athlete AS athlete
                    ON athlete.athlete_id = log.athlete_id
                  WHERE athlete.team_id = :team_id
                    AND log.dispatched_at >= :since
                    AND log.session_date IS NOT NULL
                  GROUP BY log.athlete_id, log.questionnaire_id,
                           log.session_date
                ), assessed AS (
                  SELECT target.*,
                         EXISTS (
                           SELECT 1
                           FROM core.questionnaire_response AS response
                           WHERE response.athlete_id = target.athlete_id
                             AND response.questionnaire_id = target.questionnaire_id
                             AND response.session_date = target.session_date
                         ) AS responded
                  FROM targets AS target
                )
                SELECT count(*) AS total,
                       count(*) FILTER (WHERE sent) AS sent,
                       count(*) FILTER (WHERE failed) AS failed,
                       count(*) FILTER (WHERE opted_out) AS opted_out,
                       count(*) FILTER (WHERE responded) AS responded
                FROM assessed
                """
            ),
            {"team_id": team_id, "since": since},
        )
    ).mappings().one()
    unattributed = int(
        (
            await session.execute(
                text(
                    """
                    SELECT count(*)
                    FROM core.whatsapp_dispatch_log AS log
                    JOIN core.athlete AS athlete
                      ON athlete.athlete_id = log.athlete_id
                    WHERE athlete.team_id = :team_id
                      AND log.dispatched_at >= :since
                      AND log.session_date IS NULL
                    """
                ),
                {"team_id": team_id, "since": since},
            )
        ).scalar_one()
    )
    total = int(result["total"])
    responded = int(result["responded"])
    return DispatchSummaryResult(
        window=window,
        sent=int(result["sent"]),
        delivered=None,
        opted_out=int(result["opted_out"]),
        failed=int(result["failed"]),
        responded=responded,
        response_rate=round(responded / total, 4) if total else None,
        unattributed=unattributed,
    )
