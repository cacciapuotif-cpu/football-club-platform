from uuid import uuid4

import pytest
from app.routers.honest_insights import ObjectiveInsightCardRead
from app.services.recommendations import LOW_VS_TEAM, team_objective_insights
from pydantic import ValidationError

TEAM_ID = uuid4()


class MappingResult:
    def __init__(self, rows):
        self.rows = rows

    def mappings(self):
        return self.rows


class FakeSession:
    def __init__(self, rows):
        self.rows = rows

    async def execute(self, *_args, **_kwargs):
        return MappingResult(self.rows)


def _row(touches: float, suffix: str) -> dict:
    return {
        "player_id": uuid4(),
        "team_id": TEAM_ID,
        "team_name": "Squadra Test",
        "athlete_id": uuid4(),
        "first_name": f"Atleta{suffix}",
        "last_name": "Test",
        "total_distance": None,
        "top_speed": None,
        "hsr": None,
        "touches_per_min": touches,
        "work_rate": None,
    }


@pytest.mark.asyncio
async def test_home_reuses_objective_gate_and_never_emits_info_fallback() -> None:
    low = _row(7.0, "Low")
    rows = [low, _row(10.0, "A"), _row(10.0, "B"), _row(10.0, "C")]

    cards = await team_objective_insights(
        FakeSession(rows),
        uuid4(),
        uuid4(),
    )

    assert len(cards) == 1
    assert cards[0]["athlete_id"] == low["athlete_id"]
    assert cards[0]["metric"] == "touches_per_min"
    assert cards[0]["team_name"] == "Squadra Test"
    assert cards[0]["ratio"] == 0.7
    assert cards[0]["priority"] == "low"
    assert all(card["ratio"] < LOW_VS_TEAM for card in cards)
    assert all(card["priority"] != "info" for card in cards)


@pytest.mark.asyncio
async def test_home_does_not_relax_gate_or_small_team_requirement() -> None:
    exact_threshold = _row(8.5, "Threshold")
    enough_rows = [
        exact_threshold,
        _row(10.0, "A"),
        _row(10.0, "B"),
        _row(10.0, "C"),
    ]
    too_few_rows = [_row(5.0, "Low"), _row(10.0, "A"), _row(10.0, "B")]

    assert await team_objective_insights(
        FakeSession(enough_rows), uuid4(), uuid4()
    ) == []
    assert await team_objective_insights(
        FakeSession(too_few_rows), uuid4(), uuid4()
    ) == []


def test_bff_contract_rejects_a_below_gate_claim_at_or_above_threshold() -> None:
    with pytest.raises(ValidationError):
        ObjectiveInsightCardRead.model_validate(
            {
                "athlete_id": uuid4(),
                "athlete_name": "A. Test",
                "team_name": "Squadra Test",
                "metric": "touches_per_min",
                "priority": "low",
                "message": "Messaggio",
                "coach_note": "Nota",
                "evidence": "Evidenza",
                "ratio": LOW_VS_TEAM,
                "drill_down_url": "/monitoring",
            }
        )


@pytest.mark.asyncio
async def test_organization_scope_never_compares_athletes_across_teams() -> None:
    isolated_low = _row(1.0, "Isolated")
    isolated_low["team_id"] = uuid4()
    isolated_low["team_name"] = "Squadra senza confronto"
    rows = [isolated_low, _row(10.0, "A"), _row(10.0, "B"), _row(10.0, "C")]

    cards = await team_objective_insights(FakeSession(rows), None, uuid4())

    assert cards == []
