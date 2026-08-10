"""Pseudonymous, one-way athlete provisioning from the platform source of truth."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


@dataclass(frozen=True, slots=True)
class ProvisionedAthlete:
    athlete_id: UUID
    team_id: UUID
    birth_year: int
    active: bool


async def upsert_provisioned_athlete(
    session: AsyncSession,
    *,
    athlete_id: UUID,
    team_id: UUID,
    birth_year: int,
    active: bool,
) -> ProvisionedAthlete:
    """Upsert only core identity references; consent and restricted PII are untouched."""

    row = (
        await session.execute(
            text(
                """
                INSERT INTO core.athlete (athlete_id, team_id, birth_year, active)
                VALUES (:athlete_id, :team_id, :birth_year, :active)
                ON CONFLICT (athlete_id) DO UPDATE
                SET team_id = EXCLUDED.team_id,
                    birth_year = EXCLUDED.birth_year,
                    active = EXCLUDED.active
                RETURNING athlete_id, team_id, birth_year, active
                """
            ),
            {
                "athlete_id": athlete_id,
                "team_id": team_id,
                "birth_year": birth_year,
                "active": active,
            },
        )
    ).mappings().one()
    return ProvisionedAthlete(**row)
