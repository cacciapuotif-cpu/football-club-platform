"""One-way pseudonymous roster provisioning to the questionnaires service."""

from __future__ import annotations

from app.models.player import Player
from app.models.sessions_wellness import Athlete, AthleteStatus
from app.services.questionnaires_bff import QuestionnairesBffClient


async def provision_player_athlete(
    client: QuestionnairesBffClient,
    player: Player,
    athlete: Athlete,
) -> dict | None:
    """Send the shared UUID and minimum roster fields; never send PII or consent."""

    if player.team_id is None:
        return None
    return await client.provision_athlete(
        athlete_id=athlete.athlete_id,
        team_id=player.team_id,
        birth_year=player.date_of_birth.year,
        active=(player.is_active and athlete.status == AthleteStatus.ACTIVE),
    )
