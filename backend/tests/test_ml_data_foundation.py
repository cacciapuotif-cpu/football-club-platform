from __future__ import annotations

from datetime import date
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.models.injury_event import InjuryEvent
from app.models.player import Player
from app.models.session import TrainingSession
from app.models.user import User, UserRole
from app.routers import injuries as injuries_router
from app.routers import training_loads as training_loads_router
from app.schemas.injury_event import InjuryEventCloseRequest, InjuryEventCreate
from app.schemas.training_load import TrainingLoadCreate


class _FakeResult:
    def __init__(self, scalar=None):
        self._scalar = scalar

    def scalar_one_or_none(self):
        return self._scalar


class _FakeAsyncSession:
    def __init__(self, execute_results: list[_FakeResult]):
        self._execute_results = execute_results
        self._index = 0
        self.added = []
        self.deleted = []
        self.commit_calls = 0
        self.refresh_calls = 0

    async def execute(self, stmt, params=None):
        if self._index >= len(self._execute_results):
            raise AssertionError("execute called more times than expected")
        result = self._execute_results[self._index]
        self._index += 1
        return result

    def add(self, item):
        self.added.append(item)

    async def delete(self, item):
        self.deleted.append(item)

    async def commit(self):
        self.commit_calls += 1

    async def refresh(self, item):
        self.refresh_calls += 1


def _user(org_id=None) -> User:
    return User(
        id=uuid4(),
        email="staff@example.com",
        hashed_password="",
        full_name="Staff",
        role=UserRole.ADMIN,
        is_active=True,
        organization_id=org_id or uuid4(),
    )


def _player(user: User) -> Player:
    return Player(
        id=uuid4(),
        first_name="Luca",
        last_name="Bianchi",
        date_of_birth=date(2004, 5, 12),
        nationality="IT",
        role_primary="MF",
        organization_id=user.organization_id,
    )


@pytest.mark.asyncio
async def test_create_injury_event_is_scoped_and_keeps_open_severity_null():
    current_user = _user()
    player = _player(current_user)
    session = _FakeAsyncSession([_FakeResult(scalar=player)])

    payload = InjuryEventCreate(
        player_id=player.id,
        date_onset=date(2026, 7, 1),
        injury_type="muscle",
        body_location="hamstring",
        mechanism="non_contact",
    )

    response = await injuries_router.create_injury(payload, session=session, current_user=current_user)

    assert response.org_id == current_user.organization_id
    assert response.player_id == player.id
    assert response.severity_days_lost is None
    assert session.added[0].org_id == current_user.organization_id
    assert session.added[0].created_by == current_user.id
    assert session.commit_calls == 1
    assert session.refresh_calls == 1


@pytest.mark.asyncio
async def test_close_injury_event_calculates_days_lost():
    current_user = _user()
    injury = InjuryEvent(
        id=uuid4(),
        org_id=current_user.organization_id,
        player_id=uuid4(),
        date_onset=date(2026, 7, 1),
        injury_type="tendon",
        body_location="achilles",
        mechanism="overuse",
    )
    session = _FakeAsyncSession([_FakeResult(scalar=injury)])

    response = await injuries_router.close_injury(
        injury_id=injury.id,
        payload=InjuryEventCloseRequest(date_return=date(2026, 7, 15)),
        session=session,
        current_user=current_user,
    )

    assert response.date_return == date(2026, 7, 15)
    assert response.severity_days_lost == 14
    assert injury.severity_days_lost == 14
    assert session.commit_calls == 1


@pytest.mark.asyncio
async def test_cross_tenant_injury_event_is_not_readable():
    current_user = _user()
    session = _FakeAsyncSession([_FakeResult(scalar=None)])

    with pytest.raises(HTTPException) as exc:
        await injuries_router.get_injury(uuid4(), session=session, current_user=current_user)

    assert exc.value.status_code == 404


def test_injury_event_rejects_return_before_onset():
    with pytest.raises(ValidationError):
        InjuryEventCreate(
            player_id=uuid4(),
            date_onset=date(2026, 7, 10),
            date_return=date(2026, 7, 9),
            injury_type="joint",
            body_location="ankle",
        )


@pytest.mark.asyncio
async def test_training_load_post_calculates_srpe_and_checks_scope():
    current_user = _user()
    player = _player(current_user)
    training_session = TrainingSession(
        id=uuid4(),
        session_date=date(2026, 7, 11),
        session_type="TRAINING",
        duration_min=75,
        team_id=uuid4(),
        organization_id=current_user.organization_id,
    )
    session = _FakeAsyncSession([_FakeResult(scalar=player), _FakeResult(scalar=training_session)])

    response = await training_loads_router.create_training_load(
        payload=TrainingLoadCreate(
            player_id=player.id,
            session_id=training_session.id,
            date=date(2026, 7, 11),
            duration_min=75,
            rpe=6,
            session_type="training",
        ),
        session=session,
        current_user=current_user,
    )

    assert response.srpe_load == 450.0
    assert response.org_id == current_user.organization_id
    assert session.added[0].srpe_load == 450.0
    assert session.commit_calls == 1


def test_training_load_validates_rpe_range():
    with pytest.raises(ValidationError):
        TrainingLoadCreate(
            player_id=uuid4(),
            date=date(2026, 7, 11),
            duration_min=75,
            rpe=11,
            session_type="training",
        )
