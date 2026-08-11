#!/usr/bin/env python3
"""Load a privacy-safe Playermaker export into two throwaway staging DBs."""

from __future__ import annotations

import asyncio
import json
import os
from collections import defaultdict
from dataclasses import asdict
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.database import async_session_maker
from app.importers.playermaker_staging import (
    PseudonymousSessionLoad,
    load_privacy_safe_export,
)
from app.models.organization import Organization
from app.models.player import DominantFoot, Player, PlayerRole
from app.models.sessions_wellness import Athlete, Session, SessionParticipation
from app.models.team import Team
from app.models.training_load import TrainingLoad

STAGING_ORG_ID = UUID("c9f3cc1a-bcb0-4629-b00e-a8778d1b44a3")
STAGING_TEAM_ID = UUID("3f4eb8ea-b172-4b96-91bd-29690d4b9b8d")
SYNTHETIC_DOB = date(2000, 1, 1)


def _required_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"{name} is required")
    return value


def _choose_verification_records(
    records: list[PseudonymousSessionLoad],
) -> tuple[PseudonymousSessionLoad, PseudonymousSessionLoad | None]:
    by_athlete: dict[UUID, list[PseudonymousSessionLoad]] = defaultdict(list)
    for record in records:
        by_athlete[record.athlete_id].append(record)

    mature: list[PseudonymousSessionLoad] = []
    immature: list[PseudonymousSessionLoad] = []
    for athlete_records in by_athlete.values():
        ordered = sorted(athlete_records, key=lambda item: item.session_date)
        for index, record in enumerate(ordered):
            distance_history = {
                item.session_date
                for item in ordered[:index]
                if item.total_distance_m is not None
            }
            sprint_history = {
                item.session_date
                for item in ordered[:index]
                if item.sprint_distance_m is not None
            }
            if (
                record.total_distance_m is not None
                and record.sprint_distance_m is not None
                and len(distance_history) >= 14
                and len(sprint_history) >= 14
            ):
                mature.append(record)
            elif record.total_distance_m is not None and len(distance_history) < 14:
                immature.append(record)

    if not mature:
        raise RuntimeError("No pseudonymous athlete has enough objective history for verification")
    mature_record = max(mature, key=lambda item: item.session_date)
    immature_record = max(immature, key=lambda item: item.session_date) if immature else None
    return mature_record, immature_record


async def _load_platform(records: list[PseudonymousSessionLoad]) -> None:
    athlete_records: dict[UUID, PseudonymousSessionLoad] = {}
    session_records: dict[UUID, list[PseudonymousSessionLoad]] = defaultdict(list)
    for record in records:
        athlete_records.setdefault(record.athlete_id, record)
        session_records[record.platform_session_id].append(record)

    async with async_session_maker() as database:
        database.add(
            Organization(
                id=STAGING_ORG_ID,
                name="NextGoal Staging Throwaway",
                slug="demo-fc",
                benchmark_opt_in=False,
            )
        )
        await database.flush()
        database.add(
            Team(
                id=STAGING_TEAM_ID,
                name="Coorte tecnica pseudonima",
                category="STAGING",
                organization_id=STAGING_ORG_ID,
            )
        )
        await database.flush()

        for record in athlete_records.values():
            database.add(
                Player(
                    id=record.player_id,
                    external_id=record.synthetic_label,
                    first_name="Atleta",
                    last_name=record.synthetic_label,
                    date_of_birth=SYNTHETIC_DOB,
                    role_primary=PlayerRole.MF,
                    dominant_foot=DominantFoot.RIGHT,
                    consent_given=False,
                    is_minor=False,
                    organization_id=STAGING_ORG_ID,
                    team_id=STAGING_TEAM_ID,
                    notes="Identita sintetica per staging usa-e-getta",
                )
            )
        await database.flush()

        for record in athlete_records.values():
            database.add(
                Athlete(
                    athlete_id=record.athlete_id,
                    tenant_id=STAGING_ORG_ID,
                    player_id=record.player_id,
                    pii_token=None,
                )
            )
        await database.flush()

        for platform_session_id, participant_records in session_records.items():
            representative = participant_records[0]
            duration = max(item.duration_min for item in participant_records)
            start = datetime.combine(representative.session_date, time(10), UTC)
            database.add(
                Session(
                    session_id=platform_session_id,
                    tenant_id=STAGING_ORG_ID,
                    team_id=STAGING_TEAM_ID,
                    type=representative.session_type,
                    start_ts=start,
                    end_ts=start + timedelta(minutes=duration),
                    rpe_avg=None,
                    load=None,
                    notes="Metriche oggettive Playermaker pseudonimizzate · staging throwaway",
                )
            )

        for record in records:
            database.add(
                SessionParticipation(
                    tenant_id=STAGING_ORG_ID,
                    session_id=record.platform_session_id,
                    athlete_id=record.athlete_id,
                    rpe=None,
                    load=None,
                    status="completed",
                )
            )
            database.add(
                TrainingLoad(
                    org_id=STAGING_ORG_ID,
                    player_id=record.player_id,
                    session_id=None,
                    date=record.session_date,
                    duration_min=record.duration_min,
                    rpe=None,
                    srpe_load=None,
                    total_distance_m=record.total_distance_m,
                    work_rate_m_min=record.work_rate_m_min,
                    hid_m=record.hid_m,
                    sprint_distance_m=record.sprint_distance_m,
                    sprint_count=record.sprint_count,
                    top_speed_ms=record.top_speed_ms,
                    intense_accel_count=record.intense_accel_count,
                    high_accel_efforts=record.high_accel_efforts,
                    high_decel_efforts=record.high_decel_efforts,
                    session_source="playermaker",
                    external_session_id=record.external_session_id,
                    aggregated_from_phases=record.aggregated_from_phases,
                    metrics_extra=record.metrics_extra,
                    session_type=record.session_type,
                )
            )
        await database.commit()


async def _load_producer(records: list[PseudonymousSessionLoad]) -> None:
    engine = create_async_engine(_required_env("PRODUCER_DATABASE_URL"))
    athletes = {
        record.athlete_id: {
            "athlete_id": record.athlete_id,
            "team_id": STAGING_TEAM_ID,
            "birth_year": SYNTHETIC_DOB.year,
        }
        for record in records
    }
    wearable = [
        {
            "session_id": record.wearable_session_id,
            "athlete_id": record.athlete_id,
            "session_date": record.session_date,
            "source_device": "playermaker-staging",
            "duration_min": record.duration_min,
            "total_distance": record.total_distance_m,
            "hsr_distance": record.hid_m,
            "sprint_distance": record.sprint_distance_m,
            "accel_count": record.high_accel_efforts,
            "decel_count": record.high_decel_efforts,
            "peak_speed": record.top_speed_ms,
        }
        for record in records
    ]
    async with engine.begin() as connection:
        await connection.execute(
            text(
                """
                INSERT INTO core.athlete (athlete_id, team_id, birth_year, active)
                VALUES (:athlete_id, :team_id, :birth_year, true)
                ON CONFLICT (athlete_id) DO NOTHING
                """
            ),
            list(athletes.values()),
        )
        await connection.execute(
            text(
                """
                INSERT INTO core.wearable_session (
                    session_id, athlete_id, session_date, source_device,
                    duration_min, total_distance, hsr_distance, sprint_distance,
                    accel_count, decel_count, player_load, peak_speed
                ) VALUES (
                    :session_id, :athlete_id, :session_date, :source_device,
                    :duration_min, :total_distance, :hsr_distance, :sprint_distance,
                    :accel_count, :decel_count, NULL, :peak_speed
                )
                ON CONFLICT (session_id) DO NOTHING
                """
            ),
            wearable,
        )
    await engine.dispose()


async def main() -> None:
    source = Path(_required_env("PLAYMAKER_EXPORT_PATH"))
    report_path = Path(_required_env("PLAYMAKER_REPORT_PATH"))
    records, report = load_privacy_safe_export(
        source,
        hmac_secret=_required_env("PLAYMAKER_STAGING_HMAC_SECRET"),
    )
    if not records:
        raise RuntimeError("The privacy-safe import produced no objective records")

    mature, immature = _choose_verification_records(records)
    await _load_platform(records)
    await _load_producer(records)

    safe_report = {
        **asdict(report),
        "platform_sessions": len({record.platform_session_id for record in records}),
        "training_load_rows": len(records),
        "wearable_session_rows": len(records),
        "rpe_rows": 0,
        "srpe_rows": 0,
        "player_load_rows": 0,
        "verification": {
            "mature": {
                "athlete_id": str(mature.athlete_id),
                "player_id": str(mature.player_id),
                "session_id": str(mature.platform_session_id),
                "date": mature.session_date.isoformat(),
                "total_distance_m": mature.total_distance_m,
            },
            "immature": (
                {
                    "athlete_id": str(immature.athlete_id),
                    "player_id": str(immature.player_id),
                    "session_id": str(immature.platform_session_id),
                    "date": immature.session_date.isoformat(),
                }
                if immature
                else None
            ),
        },
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(safe_report, indent=2), encoding="utf-8")
    print(json.dumps({key: value for key, value in safe_report.items() if key != "verification"}))


if __name__ == "__main__":
    asyncio.run(main())
