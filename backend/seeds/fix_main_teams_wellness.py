"""
Fix: crea Athletes, Sessions, WellnessReadings, Features e Predictions
per i team principali di demo-fc che non hanno ancora dati wellness.

Usa la stessa logica idempotente di seed_wellness_sessions.py.
"""

from __future__ import annotations

import asyncio
import random
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable
from uuid import NAMESPACE_DNS, UUID, uuid4, uuid5

import numpy as np
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import col

import sys

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.config import settings
from app.database import async_session_maker, set_rls_context
from app.models.organization import Organization
from app.models.player import Player, PlayerRole
from app.models.sessions_wellness import (
    Alert,
    AlertStatus,
    Athlete,
    Feature,
    Prediction,
    PredictionSeverity,
    Session,
    SessionParticipation,
    SessionParticipationStatus,
    SessionType,
    WellnessReading,
)
from app.models.team import Team

# Solo i team principali (non creati dalla wellness seed)
MAIN_TEAMS_ORG_SLUG = "demo-fc"
WELLNESS_SEED_TEAMS = {"Primavera", "U18 Elite", "U17 Elite", "U16 Academy",
                       "U19 Aurora", "U18 Aurora", "U17 Aurora", "U16 Aurora"}

DAYS_BACK = 90


def _session_id(tenant: UUID, team: UUID, session_date: date, session_type: SessionType) -> UUID:
    return uuid5(NAMESPACE_DNS, f"{tenant}-{team}-{session_date.isoformat()}-{session_type.value}")


def _alert_id(tenant: UUID, athlete: UUID, event_date: date, policy: str) -> UUID:
    return uuid5(NAMESPACE_DNS, f"alert-{tenant}-{athlete}-{event_date.isoformat()}-{policy}")


def _prediction_id(tenant: UUID, athlete: UUID, event_date: date) -> UUID:
    return uuid5(NAMESPACE_DNS, f"prediction-{tenant}-{athlete}-{event_date.isoformat()}")


async def ensure_athlete(session: AsyncSession, org: Organization, player: Player) -> UUID:
    """Crea o recupera athlete con UUID deterministico."""
    deterministic_id = uuid5(NAMESPACE_DNS, f"athlete-{player.id}")
    result = await session.execute(
        select(Athlete).where(
            col(Athlete.athlete_id) == deterministic_id,
            col(Athlete.tenant_id) == org.id
        )
    )
    athlete = result.scalar_one_or_none()
    if not athlete:
        athlete = Athlete(
            athlete_id=deterministic_id,
            tenant_id=org.id,
            player_id=player.id,
            pii_token=f"token-{player.id}",
        )
        session.add(athlete)
        await session.flush()
    elif athlete.player_id is None:
        athlete.player_id = player.id
    return deterministic_id


async def seed_team_wellness(
    session: AsyncSession,
    org: Organization,
    team: Team,
    players: list[Player],
) -> None:
    """Genera dati wellness completi per un team."""
    today = datetime.now(timezone.utc).date()
    start_day = today - timedelta(days=DAYS_BACK)

    # Crea athletes
    athlete_map: dict[UUID, dict] = {}
    for player in players:
        athlete_id = await ensure_athlete(session, org, player)
        athlete_map[athlete_id] = {
            "player": player,
            "baseline_hrv": random.uniform(70, 115),
            "baseline_sleep": random.uniform(7.0, 8.5),
        }

    daily_metrics: dict[UUID, list[dict]] = defaultdict(list)

    for day_offset in range(DAYS_BACK):
        current_date = start_day + timedelta(days=day_offset)
        weekday = current_date.weekday()

        # Tipo sessione per giorno
        session_type = None
        if weekday in {0, 2, 4}:
            session_type = SessionType.TRAINING
        elif weekday == 5:
            session_type = SessionType.MATCH
        elif weekday == 1:
            session_type = SessionType.RECOVERY

        if session_type:
            start_ts = datetime.combine(current_date, datetime.min.time(), tzinfo=timezone.utc) + timedelta(hours=16)
            end_ts = start_ts + timedelta(hours=2)
            session_uuid = _session_id(org.id, team.id, current_date, session_type)

            session_obj = await session.get(Session, session_uuid)
            if not session_obj:
                base_load = {
                    SessionType.TRAINING: random.uniform(320, 500),
                    SessionType.MATCH: random.uniform(480, 660),
                    SessionType.RECOVERY: random.uniform(130, 260),
                }[session_type]

                if (day_offset // 7) % 3 == 1:
                    base_load *= 1.15

                session_obj = Session(
                    session_id=session_uuid,
                    tenant_id=org.id,
                    team_id=team.id,
                    type=session_type,
                    start_ts=start_ts,
                    end_ts=end_ts,
                    rpe_avg=round(base_load / 100, 2),
                    load=round(base_load, 2),
                    notes=f"{session_type.value.title()} - {team.name} auto-generated",
                )
                session.add(session_obj)

            for athlete_id, ctx in athlete_map.items():
                participation_id = uuid5(NAMESPACE_DNS, f"sp-{session_obj.session_id}-{athlete_id}")
                if await session.get(SessionParticipation, participation_id):
                    continue

                load_factor = random.uniform(0.88, 1.12)
                travel_penalty = 1.1 if (day_offset // 14) % 2 == 0 and session_type == SessionType.MATCH else 1.0
                adjusted_load = (session_obj.load or 0) * load_factor * travel_penalty
                rpe = min(10.0, max(3.0, adjusted_load / 70))

                session.add(SessionParticipation(
                    id=participation_id,
                    tenant_id=org.id,
                    session_id=session_obj.session_id,
                    athlete_id=athlete_id,
                    rpe=round(rpe, 2),
                    load=round(adjusted_load, 2),
                    status=SessionParticipationStatus.COMPLETED,
                ))
                daily_metrics[athlete_id].append({"date": current_date, "load": adjusted_load})

        # Wellness giornaliero per ogni atleta
        for athlete_id, ctx in athlete_map.items():
            fatigue_spike = 1.5 if day_offset in {20, 21, 22, 60, 61} else 0.0
            illness_factor = 1.2 if (day_offset // 21) % 4 == 3 and weekday in {0, 1} else 0.0

            baseline_hrv = ctx["baseline_hrv"]
            baseline_sleep = ctx["baseline_sleep"]

            sleep = max(5.0, random.gauss(baseline_sleep - fatigue_spike, 0.6))
            hrv = max(55.0, random.gauss(baseline_hrv - fatigue_spike * 5 - illness_factor * 3, 6))
            resting_hr = random.gauss(56 + fatigue_spike * 4 + illness_factor * 5, 3)
            fatigue = min(10.0, max(1.0, random.gauss(5 + fatigue_spike * 2 + illness_factor * 1.5, 1.2)))
            soreness = min(10.0, max(1.0, random.gauss(4 + fatigue_spike, 1.1)))
            mood = min(10.0, max(1.0, 8 - fatigue_spike * 1.5 - illness_factor * 1.2 + random.gauss(0, 0.5)))

            for metric, value, source in [
                ("SLEEP_HOURS", sleep, "SURVEY"),
                ("HRV", hrv, "WEARABLE"),
                ("RESTING_HR", resting_hr, "WEARABLE"),
                ("FATIGUE", fatigue, "SURVEY"),
                ("SORENESS", soreness, "SURVEY"),
                ("MOOD", mood, "SURVEY"),
            ]:
                reading_id = uuid5(
                    NAMESPACE_DNS,
                    f"wellness-{athlete_id}-{metric}-{current_date.isoformat()}",
                )
                if await session.get(WellnessReading, reading_id):
                    continue
                session.add(WellnessReading(
                    id=reading_id,
                    tenant_id=org.id,
                    athlete_id=athlete_id,
                    source=source,
                    metric=metric,
                    value=round(float(value), 2),
                    unit="h" if metric == "SLEEP_HOURS" else "",
                    event_ts=datetime.combine(current_date, datetime.min.time(), tzinfo=timezone.utc),
                ))

            daily_metrics[athlete_id].append({
                "date": current_date,
                "sleep": sleep, "hrv": hrv,
                "resting_hr": resting_hr,
                "fatigue": fatigue, "mood": mood,
            })

    # Calcolo features e predictions
    for athlete_id, ctx in athlete_map.items():
        records = sorted(daily_metrics[athlete_id], key=lambda x: x["date"])
        if not records:
            continue

        load_history: list[tuple[date, float]] = []
        hrv_history: list[tuple[date, float]] = []
        readiness_alerts = 0

        for rec in records:
            event_date = rec["date"]
            load_value = rec.get("load", 0.0)
            if load_value:
                load_history.append((event_date, load_value))
            hrv_history.append((event_date, rec.get("hrv", ctx["baseline_hrv"])))

            window_7 = [l for d, l in load_history if 0 <= (event_date - d).days <= 6]
            window_28 = [l for d, l in load_history if 0 <= (event_date - d).days <= 27]
            acute = sum(window_7)
            chronic = sum(window_28) / 4 if window_28 else 1.0
            acr = acute / chronic if chronic else 0.0

            hrv_vals = [v for d, v in hrv_history if 0 <= (event_date - d).days <= 27]
            hrv_baseline = float(np.mean(hrv_vals)) if hrv_vals else ctx["baseline_hrv"]

            sleep_window = [r.get("sleep", ctx["baseline_sleep"]) for r in records
                            if 0 <= (event_date - r["date"]).days <= 6]
            sleep_debt = max(0.0, 8 * len(sleep_window) - sum(sleep_window))

            fatigue_window = [r.get("fatigue", 5.0) for r in records
                              if 0 <= (event_date - r["date"]).days <= 6]
            fatigue_mean = float(np.mean(fatigue_window)) if fatigue_window else 5.0
            fatigue_std = float(np.std(fatigue_window)) if len(fatigue_window) > 1 else 1.0
            fatigue_z = (rec.get("fatigue", 5.0) - fatigue_mean) / (fatigue_std or 1.0)

            readiness = 100 - (acr * 15) - (sleep_debt * 2.5) - max(0, fatigue_z) * 10
            readiness = max(10, min(95, readiness))

            feature_timestamp = datetime.combine(event_date, datetime.min.time(), tzinfo=timezone.utc)

            for feature_name, value in [
                ("acute_chronic_ratio_7_28", round(acr, 3)),
                ("rolling_hrv_baseline_28d", round(hrv_baseline, 2)),
                ("sleep_debt_hours_7d", round(sleep_debt, 2)),
                ("wellness_survey_z", round(fatigue_z, 3)),
                ("readiness_score", round(readiness, 2)),
            ]:
                feature_pk = {
                    "tenant_id": org.id,
                    "athlete_id": athlete_id,
                    "feature_name": feature_name,
                    "event_ts": feature_timestamp,
                }
                existing = await session.get(Feature, feature_pk)
                if existing:
                    existing.feature_value = value
                else:
                    session.add(Feature(feature_value=value, **feature_pk))

            prediction_uuid = _prediction_id(org.id, athlete_id, event_date)
            severity = (
                PredictionSeverity.CRITICAL if readiness < 45
                else PredictionSeverity.HIGH if readiness < 55
                else PredictionSeverity.MEDIUM if readiness < 65
                else PredictionSeverity.LOW
            )
            drivers = {
                "acr_7_28": round(acr, 3),
                "sleep_debt": round(sleep_debt, 2),
                "fatigue_z": round(fatigue_z, 3),
                "hrv_baseline": round(hrv_baseline, 2),
            }
            prediction = await session.get(Prediction, prediction_uuid)
            if prediction:
                prediction.score = round(readiness, 2)
                prediction.severity = severity
                prediction.drivers = drivers
            else:
                session.add(Prediction(
                    id=prediction_uuid,
                    tenant_id=org.id,
                    athlete_id=athlete_id,
                    model_version=settings.ML_MODEL_VERSION,
                    score=round(readiness, 2),
                    severity=severity,
                    drivers=drivers,
                    event_ts=feature_timestamp,
                ))

            if severity in {PredictionSeverity.CRITICAL, PredictionSeverity.HIGH} and readiness_alerts < 6:
                alert_uuid = _alert_id(org.id, athlete_id, event_date, "readiness_policy_v1")
                if not await session.get(Alert, alert_uuid):
                    session.add(Alert(
                        id=alert_uuid,
                        tenant_id=org.id,
                        athlete_id=athlete_id,
                        status=AlertStatus.OPEN,
                        severity=severity,
                        policy_id="readiness_policy_v1",
                        opened_at=feature_timestamp,
                    ))
                    readiness_alerts += 1


async def main() -> None:
    print("🔧 Fix: creazione Athletes e dati Wellness per team principali di demo-fc")

    async with async_session_maker() as session:
        # Recupera l'org demo-fc
        result = await session.execute(
            select(Organization).where(col(Organization.slug) == MAIN_TEAMS_ORG_SLUG)
        )
        org = result.scalar_one_or_none()
        if not org:
            print(f"❌ Organizzazione '{MAIN_TEAMS_ORG_SLUG}' non trovata!")
            return

        await set_rls_context(session, tenant_id=str(org.id), user_role="OWNER", user_id=str(uuid4()))

        # Recupera team principali (escludi quelli già seeded da wellness seed)
        result = await session.execute(
            select(Team).where(col(Team.organization_id) == org.id)
        )
        all_teams = list(result.scalars().all())
        main_teams = [t for t in all_teams if t.name not in WELLNESS_SEED_TEAMS]

        print(f"📋 Trovati {len(main_teams)} team principali: {[t.name for t in main_teams]}")

        for team in main_teams:
            # Recupera i player del team
            result = await session.execute(
                select(Player).where(
                    col(Player.team_id) == team.id,
                    col(Player.is_active) == True
                )
            )
            players = list(result.scalars().all())
            if not players:
                print(f"  ⚠️  {team.name}: nessun player attivo, skip")
                continue

            print(f"  ➡️  {team.name} ({team.category}): {len(players)} player → generazione wellness...")
            await seed_team_wellness(session, org, team, players)
            await session.commit()
            print(f"  ✅  {team.name}: dati wellness creati")

    print("✅ Fix completato!")


if __name__ == "__main__":
    asyncio.run(main())
