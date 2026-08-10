from datetime import date, timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError

from api.insights import MetricVsBaseline
from services.honest_insight_service import _snapshot


def _rows(history: list[int], current: int | None):
    as_of = date(2026, 8, 10)
    start = as_of - timedelta(days=len(history))
    rows = [
        (start + timedelta(days=offset), Decimal(value))
        for offset, value in enumerate(history)
    ]
    if current is not None:
        rows.append((as_of, Decimal(current)))
    return as_of, rows


def test_immature_baseline_exposes_only_the_raw_value() -> None:
    as_of, rows = _rows([1, 2, 3], 4)

    metric = _snapshot("wellness_index", rows, as_of)

    assert metric.current == 4
    assert metric.baseline_ready is False
    assert metric.baseline_mean is None
    assert metric.baseline_sd is None
    assert metric.z is None
    assert metric.vs_normal is None


def test_missing_current_is_no_data_even_with_a_mature_baseline() -> None:
    as_of, rows = _rows([1, 2] * 7, None)

    metric = _snapshot("wellness_index", rows, as_of)

    assert metric.current is None
    assert metric.baseline_ready is True
    assert metric.baseline_mean is not None
    assert metric.z is None
    assert metric.vs_normal is None


def test_zero_sd_uses_within_without_inventing_a_z_score() -> None:
    as_of, rows = _rows([3] * 14, 4)

    metric = _snapshot("sprint_distance", rows, as_of)

    assert metric.baseline_ready is True
    assert metric.baseline_sd == 0
    assert metric.z is None
    assert metric.vs_normal == "within"


@pytest.mark.parametrize(
    ("current", "expected"),
    [(0, "below"), (3, "within"), (8, "above")],
)
def test_mature_variable_baseline_uses_coach_facing_relative_states(
    current: int,
    expected: str,
) -> None:
    as_of, rows = _rows([1, 2, 3, 4, 5, 1, 2, 3, 4, 5, 1, 2, 3, 4], current)

    metric = _snapshot("srpe_load", rows, as_of)

    assert metric.z is not None
    assert metric.vs_normal == expected


def test_api_contract_rejects_relative_state_without_current_or_baseline() -> None:
    with pytest.raises(ValidationError):
        MetricVsBaseline(
            code="wellness_index",
            current=None,
            baseline_mean=3,
            baseline_sd=1,
            z=-1,
            vs_normal="below",
            baseline_ready=True,
        )

    with pytest.raises(ValidationError):
        MetricVsBaseline(
            code="wellness_index",
            current=2,
            baseline_mean=None,
            baseline_sd=None,
            z=None,
            vs_normal="within",
            baseline_ready=False,
        )
