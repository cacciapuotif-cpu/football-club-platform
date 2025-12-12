"""
Tests for the ML player progress framework.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, List
from uuid import UUID, uuid4

import numpy as np
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.database import get_session
from app.ml.player_progress import inference
from app.ml.player_progress.config import INPUT_DIM
from app.ml.player_progress.features import build_feature_vector
from app.routers.ml_player_progress import router as ml_player_progress_router


@pytest.mark.asyncio
async def test_build_feature_vector_handles_empty_data():
    """Ensure feature builder gracefully handles missing historical data."""

    @dataclass
    class _FakeScalarSequence:
        values: Iterable[Any]

        def all(self):
            return list(self.values)

    @dataclass
    class _FakeResult:
        rows: List[Any] | None = None
        scalar_values: List[Any] | None = None

        def all(self):
            return list(self.rows or [])

        def scalars(self):
            return _FakeScalarSequence(self.scalar_values or [])

    class _FakeAsyncSession:
        def __init__(self):
            self._results = [
                _FakeResult(rows=None, scalar_values=[]),  # wellness records
                _FakeResult(rows=[]),  # training loads
                _FakeResult(rows=[]),  # coach ratings
                _FakeResult(rows=[]),  # match coach ratings
                _FakeResult(rows=[]),  # performance index
            ]
            self._index = 0

        async def execute(self, _stmt):
            if self._index >= len(self._results):
                raise AssertionError("execute called more times than expected")
            result = self._results[self._index]
            self._index += 1
            return result

    fake_session = _FakeAsyncSession()
    vector = await build_feature_vector(uuid4(), fake_session)

    assert vector.shape == (INPUT_DIM,)
    assert np.allclose(vector, 0.0)


def test_ml_player_progress_endpoint_returns_payload(monkeypatch):
    """Router returns structured payload using overridden dependencies."""

    async def _fake_predict(player_id: UUID, _db):
        return {
            "player_id": str(player_id),
            "injury": {"probability": 0.2, "level": "green"},
            "technical": {"class": "stable", "probabilities": [0.1, 0.8, 0.1]},
            "tactical": {"class": "improving", "probabilities": [0.1, 0.2, 0.7]},
            "psychological": {"class": "stable", "probabilities": [0.2, 0.5, 0.3]},
        }

    monkeypatch.setattr(
        inference,
        "predict_player_progress",
        _fake_predict,
    )

    async def _dummy_session():
        yield None

    test_app = FastAPI()
    test_app.include_router(ml_player_progress_router)
    test_app.dependency_overrides[get_session] = _dummy_session

    client = TestClient(test_app)
    player_id = uuid4()
    try:
        response = client.get(f"/api/v1/ml/player-progress/{player_id}")
    finally:
        test_app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 200
    payload = response.json()
    assert payload["player_id"] == str(player_id)
    assert payload["injury"]["level"] == "green"
    assert len(payload["technical"]["probabilities"]) == 3

