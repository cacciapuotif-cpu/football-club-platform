from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from statistics import mean, pstdev
from unittest.mock import patch
from uuid import UUID, uuid4

import pytest

from jobs.scoring import (
    ACWR_DISCLAIMER,
    compute_derived_scores,
    enqueue_recent_recovery,
)
from tests.integration.test_initial_migration import (
    _alembic,
    _connect,
    _create_athlete,
    _create_questionnaire,
    _grant_required_consents,
    _require_database_environment,
)

pytestmark = pytest.mark.integration


@dataclass(frozen=True, slots=True)
class ScoringTarget:
    athlete_id: UUID
    srpe_id: UUID
    rpe_question_id: UUID
    wellness_id: UUID
    wellness_question_id: UUID
    reverse_question_id: UUID


class RecordingQueue:
    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def enqueue(self, function, *args, **kwargs):
        self.calls.append((function, args, kwargs))
        return object()


@pytest.fixture(autouse=True)
def database_is_upgraded() -> None:
    _require_database_environment()
    _alembic("upgrade", "head")


def _seed_target() -> ScoringTarget:
    with _connect("DATABASE_URL") as connection:
        athlete_id = _create_athlete(connection, datetime.now(UTC).year - 25)
        _grant_required_consents(connection, athlete_id)
        srpe_id = _create_questionnaire(connection, "srpe")
        wellness_id = _create_questionnaire(connection, "daily_wellness")
        rpe_question_id = uuid4()
        wellness_question_id = uuid4()
        reverse_question_id = uuid4()
        connection.execute(
            """
            INSERT INTO core.question
              (id, questionnaire_id, code, text, scale, min, max,
               reverse_scored, ord)
            VALUES
              (%s, %s, 'rpe_cr10', 'RPE', 'cr10', 0, 10, false, 1),
              (%s, %s, 'energy', 'Energy', 'likert5', 1, 5, false, 1),
              (%s, %s, 'fatigue', 'Fatigue', 'likert5', 1, 5, true, 2)
            """,
            (
                rpe_question_id,
                srpe_id,
                wellness_question_id,
                wellness_id,
                reverse_question_id,
                wellness_id,
            ),
        )
    return ScoringTarget(
        athlete_id,
        srpe_id,
        rpe_question_id,
        wellness_id,
        wellness_question_id,
        reverse_question_id,
    )


def _insert_srpe(
    target: ScoringTarget,
    session_date: date,
    *,
    rpe: Decimal | int | None,
    duration: Decimal | int | None,
) -> UUID:
    session_id = uuid4()
    response_id = uuid4()
    with _connect("DATABASE_URL") as connection:
        connection.execute(
            """
            INSERT INTO core.wearable_session
              (session_id, athlete_id, session_date, source_device, duration_min)
            VALUES (%s, %s, %s, 'synthetic-test', %s)
            """,
            (session_id, target.athlete_id, session_date, duration),
        )
        connection.execute(
            """
            INSERT INTO core.questionnaire_response
              (id, athlete_id, questionnaire_id, version, session_date, session_id)
            VALUES (%s, %s, %s, 'v1', %s, %s)
            """,
            (
                response_id,
                target.athlete_id,
                target.srpe_id,
                session_date,
                session_id,
            ),
        )
        if rpe is not None:
            connection.execute(
                """
                INSERT INTO core.response_item (response_id, question_id, value_num)
                VALUES (%s, %s, %s)
                """,
                (response_id, target.rpe_question_id, rpe),
            )
    return session_id


def _insert_wellness(
    target: ScoringTarget,
    session_date: date,
    *,
    energy: Decimal | int,
    fatigue_raw: Decimal | int,
) -> UUID:
    response_id = uuid4()
    with _connect("DATABASE_URL") as connection:
        connection.execute(
            """
            INSERT INTO core.questionnaire_response
              (id, athlete_id, questionnaire_id, version, session_date)
            VALUES (%s, %s, %s, 'v1', %s)
            """,
            (response_id, target.athlete_id, target.wellness_id, session_date),
        )
        connection.execute(
            """
            INSERT INTO core.response_item (response_id, question_id, value_num)
            VALUES (%s, %s, %s), (%s, %s, %s)
            """,
            (
                response_id,
                target.wellness_question_id,
                energy,
                response_id,
                target.reverse_question_id,
                fatigue_raw,
            ),
        )
    return response_id


def _insert_wellness_index(
    target: ScoringTarget,
    session_date: date,
    value: int,
) -> None:
    # Both transformed values equal value: reverse(6-value) == value.
    _insert_wellness(target, session_date, energy=value, fatigue_raw=6 - value)


def _scores(athlete_id: UUID, target_date: date) -> dict[str, tuple]:
    with _connect("DATABASE_URL") as connection:
        rows = connection.execute(
            """
            SELECT code::text, value, readiness::text, baseline_ready,
                   pipeline_version, computed_at
            FROM core.derived_score
            WHERE athlete_id = %s AND date = %s
            ORDER BY code::text
            """,
            (athlete_id, target_date),
        ).fetchall()
    return {row[0]: row[1:] for row in rows}


def _seed_load_series(
    target: ScoringTarget,
    target_date: date,
    loads: list[int],
) -> None:
    start = target_date - timedelta(days=len(loads) - 1)
    for offset, load in enumerate(loads):
        _insert_srpe(
            target,
            start + timedelta(days=offset),
            rpe=load,
            duration=1,
        )


def _seed_wellness_baseline(
    target: ScoringTarget,
    target_date: date,
    history: list[int],
    current: int,
) -> None:
    start = target_date - timedelta(days=len(history))
    for offset, value in enumerate(history):
        _insert_wellness_index(target, start + timedelta(days=offset), value)
    _insert_wellness_index(target, target_date, current)


def _expected_ewma(values: list[Decimal], days: int) -> Decimal:
    smoothing = Decimal(2) / Decimal(days + 1)
    current = values[0]
    for value in values[1:]:
        current = value * smoothing + current * (Decimal(1) - smoothing)
    return current


def test_srpe_load_sums_sessions_and_missing_inputs_create_no_row() -> None:
    target_date = date.today()
    complete = _seed_target()
    _insert_srpe(complete, target_date, rpe=5, duration=60)
    _insert_srpe(complete, target_date, rpe=4, duration=30)

    compute_derived_scores(complete.athlete_id, target_date, "scoring-v1")
    assert _scores(complete.athlete_id, target_date)["srpe_load"][0] == 420

    missing_duration = _seed_target()
    _insert_srpe(missing_duration, target_date, rpe=5, duration=None)
    compute_derived_scores(missing_duration.athlete_id, target_date, "scoring-v1")
    assert "srpe_load" not in _scores(missing_duration.athlete_id, target_date)

    missing_rpe = _seed_target()
    _insert_srpe(missing_rpe, target_date, rpe=None, duration=60)
    compute_derived_scores(missing_rpe.athlete_id, target_date, "scoring-v1")
    assert "srpe_load" not in _scores(missing_rpe.athlete_id, target_date)


def test_wellness_individual_baseline_minimum_and_zero_sd_guards() -> None:
    target_date = date.today()
    history = [1, 2, 3, 4, 5, 2, 3, 4, 2, 3, 4, 1, 5, 2]
    ready = _seed_target()
    _seed_wellness_baseline(ready, target_date, history, 5)
    compute_derived_scores(ready.athlete_id, target_date, "scoring-v1")
    expected = (Decimal(5) - mean(map(Decimal, history))) / pstdev(
        map(Decimal, history)
    )
    stored = _scores(ready.athlete_id, target_date)["wellness_z"]
    assert float(stored[0]) == pytest.approx(float(expected))
    assert stored[2] is True

    immature = _seed_target()
    _seed_wellness_baseline(immature, target_date, history[:13], 5)
    compute_derived_scores(immature.athlete_id, target_date, "scoring-v1")
    stored = _scores(immature.athlete_id, target_date)["wellness_z"]
    assert stored[0] == 5
    assert stored[2] is False

    zero_sd = _seed_target()
    _seed_wellness_baseline(zero_sd, target_date, [3] * 14, 4)
    compute_derived_scores(zero_sd.athlete_id, target_date, "scoring-v1")
    stored = _scores(zero_sd.athlete_id, target_date)["wellness_z"]
    assert stored[0] is None
    assert stored[2] is True


def test_reverse_scoring_happens_only_in_scoring() -> None:
    target_date = date.today()
    target = _seed_target()
    response_id = _insert_wellness(
        target,
        target_date,
        energy=4,
        fatigue_raw=1,
    )

    result = compute_derived_scores(target.athlete_id, target_date, "scoring-v1")
    assert _scores(target.athlete_id, target_date)["wellness_z"][0] == Decimal("4.5")
    assert result["scores"]["wellness_index"] == 4.5
    with _connect("DATABASE_URL") as connection:
        raw = connection.execute(
            """
            SELECT value_num FROM core.response_item
            WHERE response_id = %s AND question_id = %s
            """,
            (response_id, target.reverse_question_id),
        ).fetchone()[0]
    assert raw == 1


def test_acwr_ewma_matches_synthetic_series_and_zero_chronic_is_null() -> None:
    target_date = date.today()
    target = _seed_target()
    loads = [Decimal(value) for value in range(1, 29)]
    _seed_load_series(target, target_date, [int(value) for value in loads])

    result = compute_derived_scores(target.athlete_id, target_date, "scoring-v1")
    expected = _expected_ewma(loads, 7) / _expected_ewma(loads, 28)
    assert float(_scores(target.athlete_id, target_date)["acwr_ewma"][0]) == (
        pytest.approx(float(expected))
    )
    assert result["acwr"] == {
        "interpretation": "load_trend_monitoring",
        "disclaimer": ACWR_DISCLAIMER,
    }
    assert "injury_risk" not in result

    zero = _seed_target()
    _seed_load_series(zero, target_date, [0] * 28)
    compute_derived_scores(zero.athlete_id, target_date, "scoring-v1")
    assert _scores(zero.athlete_id, target_date)["acwr_ewma"][0] is None

    gap = _seed_target()
    _insert_srpe(gap, target_date - timedelta(days=2), rpe=5, duration=20)
    _insert_srpe(gap, target_date, rpe=5, duration=20)
    compute_derived_scores(gap.athlete_id, target_date, "scoring-v1")
    assert _scores(gap.athlete_id, target_date)["acwr_ewma"][0] == 1
    assert _scores(gap.athlete_id, target_date)["acwr_ewma"][2] is False


def test_readiness_burn_in_then_green_amber_and_red() -> None:
    target_date = date.today()
    wellness_history = [2, 4] * 7

    immature = _seed_target()
    _seed_load_series(immature, target_date, [10] * 27)
    _seed_wellness_baseline(immature, target_date, wellness_history, 3)
    compute_derived_scores(immature.athlete_id, target_date, "scoring-v1")
    assert _scores(immature.athlete_id, target_date)["readiness_flag"][1:3] == (
        "baseline",
        False,
    )

    green = _seed_target()
    _seed_load_series(green, target_date, [10] * 28)
    _seed_wellness_baseline(green, target_date, wellness_history, 3)
    compute_derived_scores(green.athlete_id, target_date, "scoring-v1")
    assert _scores(green.athlete_id, target_date)["readiness_flag"][1] == "green"

    amber = _seed_target()
    _seed_load_series(amber, target_date, [10] * 28)
    _seed_wellness_baseline(amber, target_date, wellness_history, 1)
    compute_derived_scores(amber.athlete_id, target_date, "scoring-v1")
    assert _scores(amber.athlete_id, target_date)["readiness_flag"][1] == "amber"

    red = _seed_target()
    _seed_load_series(red, target_date, [10] * 27 + [100])
    _seed_wellness_baseline(red, target_date, wellness_history, 1)
    compute_derived_scores(red.athlete_id, target_date, "scoring-v1")
    assert _scores(red.athlete_id, target_date)["readiness_flag"][1] == "red"


def test_rerun_is_idempotent_and_updates_pipeline_version_and_computed_at() -> None:
    target_date = date.today()
    target = _seed_target()
    _seed_load_series(target, target_date, [10] * 28)
    _seed_wellness_baseline(target, target_date, [2, 4] * 7, 3)

    first_result = compute_derived_scores(target.athlete_id, target_date, "v1")
    first = _scores(target.athlete_id, target_date)
    second_result = compute_derived_scores(target.athlete_id, target_date, "v2")
    second = _scores(target.athlete_id, target_date)

    assert len(first) == len(second) == 4
    assert first_result["scores"] == second_result["scores"]
    assert {row[3] for row in second.values()} == {"v2"}
    for code in first:
        assert second[code][4] >= first[code][4]


def test_missing_wellness_today_stays_null_and_never_yields_green() -> None:
    target_date = date.today()
    target = _seed_target()
    _seed_load_series(target, target_date, [10] * 28)

    result = compute_derived_scores(target.athlete_id, target_date, "scoring-v1")
    scores = _scores(target.athlete_id, target_date)
    assert scores["wellness_z"][0] is None
    assert scores["wellness_z"][2] is False
    assert scores["readiness_flag"][1] is None
    assert result["scores"]["wellness_index"] is None


def test_nightly_recovery_recomputes_late_submission_for_original_date() -> None:
    target_date = date.today() - timedelta(days=1)
    target = _seed_target()
    _seed_load_series(target, target_date, [10] * 14)
    compute_derived_scores(target.athlete_id, target_date, "before-late")
    assert _scores(target.athlete_id, target_date)["wellness_z"][0] is None

    _seed_wellness_baseline(target, target_date, [2, 4] * 7, 3)
    queue = RecordingQueue()
    with patch("jobs.scoring.get_queue", return_value=queue):
        enqueued = enqueue_recent_recovery(window_days=7, pipeline_version="nightly")

    matching = [
        call
        for call in queue.calls
        if call[1][0] == str(target.athlete_id)
        and call[1][1] == target_date.isoformat()
    ]
    assert enqueued == len(queue.calls)
    assert len(matching) == 1
    function, args, _ = matching[0]
    function(*args)

    stored = _scores(target.athlete_id, target_date)["wellness_z"]
    assert stored[0] == 0
    assert stored[3] == "nightly"
