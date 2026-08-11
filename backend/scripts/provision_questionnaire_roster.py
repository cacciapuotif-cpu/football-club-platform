#!/usr/bin/env python3
"""Provision the complete platform roster into the pseudonymous producer.

This command is intentionally write-capable, but requires both ``--apply`` and
an exact confirmation phrase. It sends only the already shared athlete UUID,
team UUID, birth year and active flag through the internal provisioning API.
"""

from __future__ import annotations

import argparse
import asyncio
import json

from app.database import async_session_maker
from app.models.player import Player
from app.models.sessions_wellness import Athlete
from app.services.athlete_provisioning import provision_player_athlete
from app.services.questionnaires_bff import get_questionnaires_bff_client
from sqlmodel import select

CONFIRMATION = "CLEAN_PRODUCER_PROVISION_ALL_PLATFORM_ATHLETES"


async def provision(*, expected_count: int, apply: bool, confirmation: str) -> dict[str, int | bool]:
    async with async_session_maker() as database:
        rows = (
            await database.execute(
                select(Player, Athlete)
                .join(Athlete, Athlete.player_id == Player.id)
                .where(Player.team_id.is_not(None))
                .order_by(Athlete.athlete_id)
            )
        ).all()

    if len(rows) != expected_count:
        raise RuntimeError(
            f"roster count changed: expected {expected_count}, found {len(rows)}"
        )
    if not apply:
        return {
            "read_only": True,
            "eligible": len(rows),
            "provisioned": 0,
            "failed": 0,
        }
    if confirmation != CONFIRMATION:
        raise RuntimeError("exact provisioning confirmation phrase is required")

    client = get_questionnaires_bff_client()
    provisioned = 0
    failed = 0
    for player, athlete in rows:
        try:
            result = await provision_player_athlete(client, player, athlete)
        except Exception:
            failed += 1
            continue
        if result is None:
            failed += 1
        else:
            provisioned += 1

    report = {
        "read_only": False,
        "eligible": len(rows),
        "provisioned": provisioned,
        "failed": failed,
    }
    if failed or provisioned != expected_count:
        raise RuntimeError(f"provisioning incomplete: {json.dumps(report, sort_keys=True)}")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Provision the pseudonymous questionnaire roster.",
    )
    parser.add_argument("--expected-count", type=int, required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm", default="")
    args = parser.parse_args()
    report = asyncio.run(
        provision(
            expected_count=args.expected_count,
            apply=args.apply,
            confirmation=args.confirm,
        )
    )
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
