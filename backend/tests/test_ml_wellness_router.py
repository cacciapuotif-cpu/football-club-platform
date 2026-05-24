from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.models.ml import MLPrediction, OverloadRiskLevel, ThresholdLevel
from app.routers import ml_wellness


class _FakeSession:
    def __init__(self):
        self.added: list[object] = []

    def add(self, item):
        self.added.append(item)


@pytest.mark.asyncio
async def test_save_prediction_uses_dedicated_session(monkeypatch):
    captured = _FakeSession()

    @asynccontextmanager
    async def _fake_session_context():
        yield captured

    monkeypatch.setattr(ml_wellness, "get_session_context", _fake_session_context)

    result = SimpleNamespace(
        threshold=ThresholdLevel.NEUTRAL,
        overload_risk_level=OverloadRiskLevel.MEDIUM,
        expected_performance=61.9,
        confidence_lower=52.1,
        confidence_upper=71.7,
        overload_probability=0.42,
        model_version="wellness-pytorch-1.0.0",
        feature_importances={"sleep_hours_7d": 0.8, "fatigue_7d": 0.1},
    )

    await ml_wellness._save_prediction(
        player_id=uuid4(),
        organization_id=uuid4(),
        result=result,
        features={
            "sleep_hours_7d": 7.5,
            "fatigue_7d": 3.0,
            "mood_7d": 4.0,
            "acwr": 1.0,
        },
        now=datetime(2026, 5, 14, 10, 5, tzinfo=timezone.utc),
    )

    assert len(captured.added) == 1
    prediction = captured.added[0]
    assert isinstance(prediction, MLPrediction)
    assert prediction.model_version == "wellness-pytorch-1.0.0"
    assert prediction.organization_id is not None
    assert prediction.prediction_date.tzinfo is None
