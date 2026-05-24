from __future__ import annotations

from uuid import uuid4

import pytest

from app.models.organization import Organization
from app.models.ml import MLPrediction, OverloadRiskLevel, ThresholdLevel
from app.models.player import Player
from app.models.user import User, UserRole
from app.models.wellness import WellnessData
from app.routers import mobile as mobile_router


class _FakeScalarSequence:
    def __init__(self, data: list | None):
        self._data = data or []

    def all(self) -> list:
        return list(self._data)


class _FakeResult:
    def __init__(self, scalar=None, rows: list | None = None):
        self._scalar = scalar
        self._rows = rows or []

    def scalar_one_or_none(self):
        return self._scalar

    def scalar_one(self):
        return self._scalar

    def scalars(self):
        return _FakeScalarSequence(self._rows)

    def all(self):
        return list(self._rows)

    def first(self):
        return self._rows[0] if self._rows else None

    def fetchall(self):
        return list(self._rows)


class _FakeAsyncSession:
    def __init__(self, execute_results: list[_FakeResult], get_map=None):
        self._execute_results = execute_results
        self._index = 0
        self._get_map = get_map or {}
        self.added = []
        self.commit_calls = 0
        self.refresh_calls = 0

    async def execute(self, stmt, params=None):
        if self._index >= len(self._execute_results):
            raise AssertionError("execute called more times than expected")
        result = self._execute_results[self._index]
        self._index += 1
        return result

    async def get(self, model, key):
        return self._get_map.get((model, key))

    def add(self, item):
        self.added.append(item)

    async def commit(self):
        self.commit_calls += 1

    async def refresh(self, item):
        self.refresh_calls += 1


def _user(role=UserRole.ADMIN, player_id=None):
    return User(
        id=uuid4(),
        email="dev@example.com",
        hashed_password="",
        full_name="Dev User",
        role=role,
        is_active=True,
        organization_id=uuid4(),
        player_id=player_id,
    )


@pytest.mark.asyncio
async def test_mobile_me_returns_permissions():
    current_user = _user()
    org = Organization(id=current_user.organization_id, name="Demo FC", slug="demo-fc")
    session = _FakeAsyncSession([], get_map={(Organization, current_user.organization_id): org})

    payload = await mobile_router.mobile_me(current_user=current_user, session=session)

    assert payload.organization.slug == "demo-fc"
    assert "dashboard:read" in payload.permissions


@pytest.mark.asyncio
async def test_mobile_login_returns_auth_payload(monkeypatch):
    current_user = _user()
    current_user.hashed_password = "stored-hash"
    org = Organization(id=current_user.organization_id, name="Demo FC", slug="demo-fc")
    session = _FakeAsyncSession([_FakeResult(scalar=current_user)], get_map={(Organization, current_user.organization_id): org})

    monkeypatch.setattr(mobile_router, "verify_password", lambda plain, hashed: plain == "secret123" and hashed == "stored-hash")

    payload = await mobile_router.mobile_login(
        payload=mobile_router.MobileLoginRequest(
            email=current_user.email,
            password="secret123",
        ),
        session=session,
    )

    assert payload.user.email == current_user.email
    assert payload.organization.slug == "demo-fc"
    assert payload.access_token
    assert payload.refresh_token


@pytest.mark.asyncio
async def test_mobile_player_trend_returns_series():
    current_user = _user()
    player = Player(
        id=uuid4(),
        first_name="Luca",
        last_name="Bianchi",
        date_of_birth="2001-10-12",
        nationality="IT",
        role_primary="MF",
        organization_id=current_user.organization_id,
    )
    trend_rows = [
        WellnessData(
            id=uuid4(),
            player_id=player.id,
            organization_id=current_user.organization_id,
            date="2026-05-10",
            sleep_hours=7.2,
            fatigue_rating=2,
            stress_rating=2,
            mood_rating=4,
        ),
        WellnessData(
            id=uuid4(),
            player_id=player.id,
            organization_id=current_user.organization_id,
            date="2026-05-11",
            sleep_hours=6.8,
            fatigue_rating=3,
            stress_rating=2,
            mood_rating=4,
        ),
    ]
    session = _FakeAsyncSession([
        _FakeResult(rows=[(player, "Prima Squadra")]),
        _FakeResult(rows=trend_rows),
    ])

    payload = await mobile_router.mobile_player_trend(
        player_id=player.id,
        current_user=current_user,
        session=session,
        range_value="7d",
    )

    assert payload.player_id == player.id
    assert payload.range == "7d"
    assert len(payload.series) == 2


@pytest.mark.asyncio
async def test_mobile_player_ml_insight_returns_prediction():
    current_user = _user()
    player = Player(
        id=uuid4(),
        first_name="Luca",
        last_name="Bianchi",
        date_of_birth="2001-10-12",
        nationality="IT",
        role_primary="MF",
        organization_id=current_user.organization_id,
    )
    prediction = MLPrediction(
        id=uuid4(),
        player_id=player.id,
        prediction_date="2026-05-14T08:00:00Z",
        expected_performance=72.0,
        confidence_lower=67.0,
        confidence_upper=78.0,
        threshold=ThresholdLevel.ATTENTION,
        overload_risk_level=OverloadRiskLevel.HIGH,
        overload_probability=0.74,
        overload_confidence_lower=0.64,
        overload_confidence_upper=0.82,
        model_version="wellness-pytorch-1.0.0",
        model_health="OK",
        feature_importances={"sleep_hours": 0.42},
        local_contributions={"sleep_hours": -0.36, "fatigue_rating": -0.28},
        natural_language_explanation="Sleep debt and fatigue are driving the current alert.",
        organization_id=current_user.organization_id,
    )
    session = _FakeAsyncSession([
        _FakeResult(rows=[(player, "Prima Squadra")]),
        _FakeResult(scalar=prediction),
    ])

    payload = await mobile_router.mobile_player_ml_insight(
        player_id=player.id,
        current_user=current_user,
        session=session,
    )

    assert payload.player_id == player.id
    assert payload.risk_level == "high"
    assert payload.model_version == "wellness-pytorch-1.0.0"
    assert payload.factors[0].key == "sleep_hours"
    assert payload.recommended_actions


@pytest.mark.asyncio
async def test_mobile_alerts_filters_team_scope():
    current_user = _user()

    class _AlertRow:
        def __init__(self, severity, message, player_name):
            self.id = uuid4()
            self.level = severity
            self.message = message
            self.player_id = uuid4()
            self.player_name = player_name
            self.resolved = False
            self.created_at = None

    session = _FakeAsyncSession([
        _FakeResult(rows=[_AlertRow("high", "High soreness", "Luca Bianchi"), _AlertRow("medium", "Sleep trend down", "Davide Serra")]),
    ])

    payload = await mobile_router.mobile_alerts(
        current_user=current_user,
        session=session,
        scope="team",
    )

    assert len(payload.items) == 2
    assert payload.items[0].severity == "high"
    assert payload.items[0].player_name == "Luca Bianchi"
    assert payload.items[0].resolved is False


@pytest.mark.asyncio
async def test_mobile_checkin_wellness_persists_entry():
    current_user = _user()
    player = Player(
        id=uuid4(),
        first_name="Luca",
        last_name="Bianchi",
        date_of_birth="2001-10-12",
        nationality="IT",
        role_primary="MF",
        organization_id=current_user.organization_id,
    )
    session = _FakeAsyncSession([_FakeResult(scalar=player)])

    payload = await mobile_router.mobile_checkin_wellness(
        payload=mobile_router.MobileCheckInRequest(
            player_id=player.id,
            fatigue=3,
            mood=4,
            stress=2,
            sleep_hours=7.5,
            notes="All good",
        ),
        current_user=current_user,
        session=session,
    )

    assert payload.success is True
    assert session.commit_calls == 1
    assert session.refresh_calls == 1
    assert session.added
