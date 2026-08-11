from decimal import Decimal
from uuid import uuid4

from jobs.forecast import _backtest_metrics


def test_external_load_backtest_never_validates_without_future_session_calendar() -> None:
    series = {
        uuid4(): [Decimal("5000")] * 30
        for _ in range(8)
    }

    metrics = _backtest_metrics(series)

    assert metrics["validation_points"] == 128
    assert metrics["normalized_mae"] == 0.0
    assert metrics["statistical_threshold_passed"] is True
    assert metrics["future_session_calendar_available"] is False
    assert metrics["blocked_reason"] == "future_session_calendar_missing"


def test_external_load_backtest_reports_insufficient_history_without_invention() -> None:
    metrics = _backtest_metrics({uuid4(): [Decimal("5000")] * 14})

    assert metrics["validation_points"] == 0
    assert metrics["normalized_mae"] is None
    assert metrics["statistical_threshold_passed"] is False
