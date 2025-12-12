"""
Seed script for generating demo data for multi-task progress prediction.

TEAM 1:
- Provide simulation utilities + placeholder DB writes.

TEAM 2:
- Adapt to real DB models (TrainingSession, WellnessReading, CoachRating, Match, etc.)
- Implement real ORM inserts.

TEAM 3:
- Harden: idempotency, validation, consistency.
"""

from __future__ import annotations

import asyncio
import logging
import random
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Dict, Tuple
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session_context
from app.models.match import Attendance, Match, MatchResult, MatchType
from app.models.player import Player
from app.models.player_session import PlayerSession
from app.models.player_stats import PlayerStats
from app.models.player_training_stats import PlayerTrainingStats
from app.models.session import SessionIntensity, SessionType, TrainingSession
from app.models.wellness import WellnessData

DEMO_TAG = "player-progress-demo-seed"
LOGGER = logging.getLogger(__name__)


# ---- Simulation Utilities ----------------------------------------------------


def simulate_session_metrics(trend: str) -> Tuple[int, int, int]:
    """Return (rpe, duration, load)."""
    base = {
        "improving": random.randint(3, 6),
        "stable": random.randint(4, 7),
        "declining": random.randint(5, 8),
    }[trend]
    duration = random.randint(45, 105)
    rpe = max(1, min(10, base + random.randint(-1, 1)))
    load = rpe * duration
    return rpe, duration, load


def simulate_sleep_hours(trend: str) -> float:
    drift = {"improving": 0.5, "stable": 0.0, "declining": -0.5}[trend]
    return round(max(4.5, min(9.5, random.uniform(6.0, 8.0) + drift)), 1)


def simulate_soreness(trend: str) -> int:
    drift = {"improving": -1, "stable": 0, "declining": 1}[trend]
    value = random.randint(2, 7) + drift
    return max(1, min(10, value))


def simulate_motivation(trend: str) -> int:
    drift = {"improving": 1, "stable": 0, "declining": -1}[trend]
    return max(3, min(10, random.randint(4, 9) + drift))


def simulate_coach_score_trend(base: float, trend: str) -> float:
    """
    trend ∈ {"improving", "stable", "declining"}
    Returns score 1–10 with noise + trend.
    """
    delta = {
        "improving": random.uniform(0.05, 0.15),
        "declining": random.uniform(-0.15, -0.05),
        "stable": random.uniform(-0.05, 0.05),
    }[trend]

    new = base + delta + random.uniform(-0.1, 0.1)
    return max(1.0, min(10.0, round(new, 2)))


def simulate_match_metrics(trend: str) -> Dict[str, float]:
    bias = {"improving": 0.1, "stable": 0.0, "declining": -0.1}[trend]
    minutes = random.randint(55, 95) if trend != "declining" else random.randint(25, 85)
    pass_acc = round(max(0.45, min(0.96, random.uniform(0.6, 0.9) + bias)), 2)
    duels = max(0, int(random.gauss(6 + bias * 10, 2)))
    xcontrib = round(random.uniform(-0.2, 0.7) + bias, 2)
    return {
        "minutes": minutes,
        "pass_accuracy": pass_acc,
        "duels_won": duels,
        "expected_contribution": xcontrib,
    }


# ---- Internal helpers -------------------------------------------------------


def _season_label(for_date: date) -> str:
    year = for_date.year
    start = year - 1 if for_date.month < 7 else year
    return f"{start}-{start + 1}"


async def _player_has_recent_seed(player_id: UUID, start: date, db: AsyncSession) -> bool:
    stmt = (
        select(func.count(WellnessData.id))
        .where(WellnessData.player_id == player_id)
        .where(WellnessData.date >= start)
        .where(WellnessData.notes == DEMO_TAG)
    )
    result = await db.execute(stmt)
    return (result.scalar() or 0) > 30


async def _training_session_for_day(
    team_id: UUID,
    org_id: UUID,
    session_day: date,
    db: AsyncSession,
    cache: Dict[Tuple[UUID, date], TrainingSession],
) -> TrainingSession:
    key = (team_id, session_day)
    if key in cache:
        return cache[key]

    stmt = (
        select(TrainingSession)
        .where(TrainingSession.team_id == team_id)
        .where(func.date(TrainingSession.session_date) == session_day)
        .where(TrainingSession.description.ilike(f"%{DEMO_TAG}%"))
        .limit(1)
    )
    result = await db.execute(stmt)
    session = result.scalars().first()
    if session is None:
        session_datetime = datetime.combine(session_day, datetime.min.time())
        session = TrainingSession(
            session_date=session_datetime,
            session_type=SessionType.TRAINING,
            duration_min=random.randint(60, 100),
            team_id=team_id,
            organization_id=org_id,
            focus="Progress Demo",
            focus_area="Integrated load",
            description=f"{DEMO_TAG} session",
            intensity=SessionIntensity.MEDIUM,
            planned_intensity=random.randint(4, 8),
            actual_intensity_avg=random.uniform(4, 8),
        )
        db.add(session)
        await db.flush()

    cache[key] = session
    return session


async def _match_for_week(
    team_id: UUID,
    org_id: UUID,
    match_day: date,
    db: AsyncSession,
    cache: Dict[Tuple[UUID, date], Match],
) -> Match:
    key = (team_id, match_day)
    if key in cache:
        return cache[key]

    stmt = (
        select(Match)
        .where(Match.team_id == team_id)
        .where(func.date(Match.match_date) == match_day)
        .where(Match.notes == DEMO_TAG)
        .limit(1)
    )
    result = await db.execute(stmt)
    match = result.scalars().first()
    if match is None:
        match_dt = datetime.combine(match_day, datetime.min.time()) + timedelta(hours=18)
        goals_for = random.randint(0, 4)
        goals_against = max(0, goals_for + random.randint(-2, 2))
        match = Match(
            match_date=match_dt,
            match_type=random.choice([MatchType.LEAGUE, MatchType.FRIENDLY]),
            team_id=team_id,
            opponent_name=f"Demo FC {random.randint(1, 30)}",
            is_home=bool(random.getrandbits(1)),
            goals_for=goals_for,
            goals_against=goals_against,
            result=random.choice([MatchResult.WIN, MatchResult.DRAW, MatchResult.LOSS]),
            organization_id=org_id,
            venue="Demo Arena",
            weather=random.choice(["sunny", "cloudy", "rainy"]),
            notes=DEMO_TAG,
        )
        db.add(match)
        await db.flush()

    cache[key] = match
    return match


# ---- Dataclasses ------------------------------------------------------------


@dataclass(slots=True)
class SeedConfig:
    min_days: int = 70
    max_days: int = 95
    min_matches: int = 6
    max_matches: int = 10


@dataclass
class SeedSummary:
    seeded_players: int = 0
    skipped_existing: int = 0
    skipped_no_team: int = 0

    def to_dict(self) -> Dict[str, int]:
        return {
            "seeded_players": self.seeded_players,
            "skipped_existing": self.skipped_existing,
            "skipped_no_team": self.skipped_no_team,
        }


# ---- Core Seeding Logic -----------------------------------------------------


async def _seed_player_history(
    player: Player,
    db: AsyncSession,
    config: SeedConfig,
    session_cache: Dict[Tuple[UUID, date], TrainingSession],
) -> str | None:
    if not player.team_id or not player.organization_id:
        return "no_team"

    days = random.randint(config.min_days, config.max_days)
    today = date.today()
    start = today - timedelta(days=days)

    if await _player_has_recent_seed(player.id, start, db):
        return "existing"

    trend = random.choice(["improving", "stable", "declining"])
    base_tech = random.uniform(4.0, 7.0)
    base_tact = random.uniform(4.0, 7.0)
    base_psych = random.uniform(4.0, 7.0)

    for offset in range(days):
        day = start + timedelta(days=offset)
        session = await _training_session_for_day(
            player.team_id, player.organization_id, day, db, session_cache
        )
        rpe, duration_min, load_value = simulate_session_metrics(trend)

        db.add(
            PlayerSession(
                player_id=player.id,
                session_id=session.id,
                rpe=Decimal(rpe),
                session_load=Decimal(load_value),
            )
        )

        sleep_hours = simulate_sleep_hours(trend)
        soreness = simulate_soreness(trend)
        motivation = simulate_motivation(trend)
        fatigue = max(1, min(10, int(load_value / 80) + random.randint(-1, 1)))
        stress = max(1, min(10, soreness + random.randint(-1, 1)))
        mood = max(1, min(10, 10 - fatigue + random.randint(-1, 1)))

        sleep_quality = int(max(1, min(5, round(sleep_hours - 2))))

        db.add(
            WellnessData(
                date=day,
                player_id=player.id,
                organization_id=player.organization_id,
                sleep_hours=sleep_hours,
                sleep_quality=sleep_quality,
                doms_rating=soreness,
                fatigue_rating=fatigue,
                stress_rating=stress,
                mood_rating=mood,
                motivation_rating=motivation,
                training_load=float(load_value),
                notes=DEMO_TAG,
            )
        )

        high_load = load_value > 500
        low_sleep = sleep_hours < 6.0
        injury_flag = high_load and (soreness >= 7 or low_sleep)

        if day.weekday() == 2:
            base_tech = simulate_coach_score_trend(base_tech, trend)
            base_tact = simulate_coach_score_trend(base_tact, trend)
            base_psych = simulate_coach_score_trend(base_psych, trend)

            db.add(
                PlayerTrainingStats(
                    player_id=player.id,
                    training_session_id=session.id,
                    organization_id=player.organization_id,
                    technical_rating=int(round(base_tech)),
                    tactical_execution=int(round(base_tact)),
                    physical_performance=int(
                        round(min(10, base_tact + random.uniform(-1, 1)))
                    ),
                    mental_focus=int(round(base_psych)),
                    participation_pct=100.0,
                    passing_accuracy=round(random.uniform(65, 92), 1),
                    shooting_accuracy=round(random.uniform(20, 65), 1),
                    dribbling_success=round(random.uniform(50, 85), 1),
                    attendance=True,
                    attitude_rating=int(
                        round(max(1, min(10, base_psych + random.uniform(-1, 1))))
                    ),
                    teamwork_rating=int(
                        round(max(1, min(10, base_tact + random.uniform(-1, 1))))
                    ),
                    injury_concern=injury_flag,
                    recommended_rest=injury_flag,
                    performance_trend=trend,
                    training_load_score=float(min(100.0, load_value / 7)),
                    coach_feedback=f"{trend.capitalize()} trajectory ({DEMO_TAG})",
                    areas_to_improve="Balance workload" if injury_flag else None,
                    positive_notes="Great commitment on drills",
                )
            )

    await db.commit()
    return trend


async def _seed_matches(
    player: Player,
    db: AsyncSession,
    config: SeedConfig,
    trend: str,
    match_cache: Dict[Tuple[UUID, date], Match],
) -> None:
    if not player.team_id or not player.organization_id:
        return

    existing_stmt = (
        select(func.count(PlayerStats.id))
        .join(Match, PlayerStats.match_id == Match.id)
        .where(PlayerStats.player_id == player.id)
        .where(Match.notes == DEMO_TAG)
    )
    existing_result = await db.execute(existing_stmt)
    if (existing_result.scalar() or 0) >= config.min_matches:
        return

    matches_to_seed = random.randint(config.min_matches, config.max_matches)
    today = date.today()

    for idx in range(matches_to_seed):
        match_day = today - timedelta(days=(idx * 7 + random.randint(0, 3)))
        match = await _match_for_week(
            player.team_id, player.organization_id, match_day, db, match_cache
        )
        metrics = simulate_match_metrics(trend)

        attendance_exists_stmt = (
            select(Attendance.id)
            .where(Attendance.match_id == match.id)
            .where(Attendance.player_id == player.id)
            .limit(1)
        )
        attendance_exists = await db.execute(attendance_exists_stmt)
        if not attendance_exists.scalar_one_or_none():
            db.add(
                Attendance(
                    match_id=match.id,
                    player_id=player.id,
                    is_starter=metrics["minutes"] >= 60,
                    minutes_played=metrics["minutes"],
                    jersey_number=player.jersey_number or random.randint(2, 99),
                    goals=random.randint(0, 2),
                    assists=random.randint(0, 2),
                    yellow_cards=random.randint(0, 1),
                    red_card=False,
                    organization_id=player.organization_id,
                    coach_rating=round(6 + metrics["expected_contribution"], 1),
                )
            )

        stats_exists_stmt = (
            select(PlayerStats.id)
            .where(PlayerStats.match_id == match.id)
            .where(PlayerStats.player_id == player.id)
            .limit(1)
        )
        stats_exists = await db.execute(stats_exists_stmt)
        if stats_exists.scalar_one_or_none():
            continue

        passes_attempted = random.randint(20, 60)
        passes_completed = int(passes_attempted * metrics["pass_accuracy"])
        shots = random.randint(0, 4)
        shots_on_target = min(shots, random.randint(0, shots))
        tackles_attempted = random.randint(1, 6)
        tackles_success = min(tackles_attempted, random.randint(1, tackles_attempted))
        dribbles_attempted = random.randint(2, 8)
        dribbles_success = min(
            dribbles_attempted,
            int(dribbles_attempted * max(0.3, metrics["pass_accuracy"] - 0.2)),
        )

        db.add(
            PlayerStats(
                player_id=player.id,
                match_id=match.id,
                season=_season_label(match_day),
                date=match_day,
                minutes_played=metrics["minutes"],
                goals=random.randint(0, 1),
                assists=random.randint(0, 1),
                shots=shots,
                shots_on_target=shots_on_target,
                passes_attempted=passes_attempted,
                passes_completed=passes_completed,
                tackles_attempted=tackles_attempted,
                tackles_success=tackles_success,
                interceptions=random.randint(0, 4),
                dribbles_attempted=dribbles_attempted,
                dribbles_success=dribbles_success,
                distance_covered_m=random.randint(8000, 11000),
                sprints=random.randint(10, 30),
                top_speed_kmh=round(random.uniform(28.0, 33.5), 2),
                performance_index=round(55 + metrics["expected_contribution"] * 20, 2),
                influence_score=round(5 + metrics["expected_contribution"] * 2, 2),
                expected_goals_xg=max(0.0, round(metrics["expected_contribution"], 2)),
                expected_assists_xa=max(
                    0.0, round(metrics["expected_contribution"] / 2, 2)
                ),
                pass_accuracy_pct=round(metrics["pass_accuracy"] * 100, 2),
                shot_accuracy_pct=round(
                    (shots_on_target / shots) * 100 if shots else 0.0, 2
                ),
                tackle_success_pct=round(
                    (tackles_success / tackles_attempted) * 100, 2
                ),
                dribble_success_pct=round(
                    (dribbles_success / dribbles_attempted) * 100, 2
                ),
                aerial_duel_success_pct=round(random.uniform(35, 75), 2),
                is_starter=metrics["minutes"] > 50,
                organization_id=player.organization_id,
            )
        )

    await db.commit()


async def seed_demo_data(
    db: AsyncSession,
    config: SeedConfig | None = None,
) -> Dict[str, int]:
    """Seed demo data for all players."""
    config = config or SeedConfig()
    summary = SeedSummary()
    session_cache: Dict[Tuple[UUID, date], TrainingSession] = {}
    match_cache: Dict[Tuple[UUID, date], Match] = {}

    players_stmt = select(Player).where(Player.is_active == True)  # noqa: E712
    result = await db.execute(players_stmt)
    players = result.scalars().all()

    for player in players:
        trend = await _seed_player_history(player, db, config, session_cache)
        if trend == "no_team":
            summary.skipped_no_team += 1
            continue
        if trend == "existing":
            summary.skipped_existing += 1
            continue
        await _seed_matches(player, db, config, trend or "stable", match_cache)
        summary.seeded_players += 1

    LOGGER.info(
        "[SEED] Player progress demo data -> seeded=%d skipped_existing=%d skipped_no_team=%d",
        summary.seeded_players,
        summary.skipped_existing,
        summary.skipped_no_team,
    )
    return summary.to_dict()


# ---- MAIN ENTRYPOINT --------------------------------------------------------


async def _run_cli_seed() -> Dict[str, int]:
    async with get_session_context() as session:
        return await seed_demo_data(session)


def main() -> None:
    """CLI entrypoint compatible with `python -m backend.app.ml.player_progress.seed_demo`."""
    logging.basicConfig(level=logging.INFO)
    result = asyncio.run(_run_cli_seed())
    print(f"[SEED] Completed: {result}")


if __name__ == "__main__":
    main()

