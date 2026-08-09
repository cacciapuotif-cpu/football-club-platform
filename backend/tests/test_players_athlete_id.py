from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.routers.players import get_player_athlete_id


class FakeResult:
    def __init__(self, *, scalar=None) -> None:
        self.scalar = scalar

    def scalar_one_or_none(self):
        return self.scalar


class FakeSession:
    def __init__(self, *results: FakeResult) -> None:
        self.results = list(results)

    async def execute(self, _statement):
        return self.results.pop(0)


@pytest.mark.asyncio
async def test_returns_athlete_id_when_player_is_synced() -> None:
    org_id = uuid4()
    player_id = uuid4()
    athlete_id = uuid4()
    session = FakeSession(
        FakeResult(scalar=str(org_id)),  # current_setting('app.tenant_id')
        FakeResult(scalar=SimpleNamespace(id=player_id, organization_id=org_id)),
        FakeResult(scalar=SimpleNamespace(athlete_id=athlete_id, tenant_id=org_id)),
    )

    result = await get_player_athlete_id(player_id, session)

    assert result.athlete_id == athlete_id


@pytest.mark.asyncio
async def test_returns_none_when_player_has_no_athlete_yet() -> None:
    org_id = uuid4()
    player_id = uuid4()
    session = FakeSession(
        FakeResult(scalar=str(org_id)),
        FakeResult(scalar=SimpleNamespace(id=player_id, organization_id=org_id)),
        FakeResult(scalar=None),
    )

    result = await get_player_athlete_id(player_id, session)

    assert result.athlete_id is None


@pytest.mark.asyncio
async def test_404s_when_player_not_found_in_org() -> None:
    org_id = uuid4()
    player_id = uuid4()
    session = FakeSession(
        FakeResult(scalar=str(org_id)),
        FakeResult(scalar=None),  # no matching player
    )

    with pytest.raises(HTTPException) as error:
        await get_player_athlete_id(player_id, session)

    assert error.value.status_code == 404
