"""
Feature extraction for the multi-task player progress framework.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Dict, Sequence
from uuid import UUID

import numpy as np
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.match import Attendance, Match
from app.models.player_session import PlayerSession
from app.models.player_stats import PlayerStats
from app.models.player_training_stats import PlayerTrainingStats
from app.models.session import TrainingSession
from app.models.wellness import WellnessData

from .config import INPUT_DIM, WINDOWS


def _as_float(value: float | int | Decimal | None) -> float:
    if value is None:
        return 0.0
    if isinstance(value, Decimal):
        return float(value)
    return float(value)


async def _fetch_wellness_records(player_id: UUID, db: AsyncSession) -> list[WellnessData]:
    """Return wellness records for the configured window."""

    window_start = date.today() - timedelta(days=WINDOWS["medium_term"])
    stmt = (
        select(WellnessData)
        .where(WellnessData.player_id == player_id)
        .where(WellnessData.date >= window_start)
        .order_by(WellnessData.date.asc())
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


def _series_from_wellness(records: Sequence[WellnessData], attr: str) -> Dict[date, float]:
    series: Dict[date, float] = {}
    for record in records:
        value = getattr(record, attr, None)
        if value is None:
            continue
        series[record.date] = _as_float(value)
    return series


async def _get_daily_loads(player_id: UUID, db: AsyncSession) -> Dict[date, float]:
    """
    Return mapping {date: cumulative session load}.

    Uses PlayerSession (session load or RPE*duration) joined with TrainingSession dates.
    """

    lookback_start = datetime.combine(
        date.today() - timedelta(days=WINDOWS["medium_term"]),
        datetime.min.time(),
    )

    stmt = (
        select(
            TrainingSession.session_date,
            PlayerSession.session_load,
            PlayerSession.rpe,
            TrainingSession.duration_min,
        )
        .join(TrainingSession, TrainingSession.id == PlayerSession.session_id)
        .where(PlayerSession.player_id == player_id)
        .where(TrainingSession.session_date >= lookback_start)
    )
    result = await db.execute(stmt)

    loads: Dict[date, float] = defaultdict(float)
    for session_date, session_load, rpe, duration in result.all():
        if session_date is None:
            continue
        day = session_date.date()
        computed_load = _as_float(session_load)
        if computed_load == 0.0:
            computed_load = _as_float(rpe) * _as_float(duration)
        loads[day] += computed_load

    return dict(loads)


async def _get_sleep_history(
    player_id: UUID,
    db: AsyncSession,
    records: Sequence[WellnessData] | None = None,
) -> Dict[date, float]:
    """Return sleep hours history from wellness readings."""

    records = records or await _fetch_wellness_records(player_id, db)
    return _series_from_wellness(records, "sleep_hours")


async def _get_soreness_history(
    player_id: UUID,
    db: AsyncSession,
    records: Sequence[WellnessData] | None = None,
) -> Dict[date, float]:
    """Return DOMS ratings from wellness readings."""

    records = records or await _fetch_wellness_records(player_id, db)
    return _series_from_wellness(records, "doms_rating")


async def _get_coach_ratings(
    player_id: UUID,
    db: AsyncSession,
) -> Dict[str, Dict[date, float]]:
    """
    Return per-session coach ratings mapped by category using PlayerTrainingStats.
    """

    start_dt = datetime.combine(
        date.today() - timedelta(days=WINDOWS["medium_term"]),
        datetime.min.time(),
    )

    stmt = (
        select(
            TrainingSession.session_date,
            PlayerTrainingStats.technical_rating,
            PlayerTrainingStats.tactical_execution,
            PlayerTrainingStats.mental_focus,
            PlayerTrainingStats.attitude_rating,
            PlayerTrainingStats.teamwork_rating,
        )
        .join(TrainingSession, TrainingSession.id == PlayerTrainingStats.training_session_id)
        .where(PlayerTrainingStats.player_id == player_id)
        .where(TrainingSession.session_date >= start_dt)
    )
    result = await db.execute(stmt)

    ratings = {
        "technical": {},
        "tactical": {},
        "psychological": {},
        "attitude": {},
        "teamwork": {},
    }

    for (
        session_date,
        technical,
        tactical,
        mental,
        attitude,
        teamwork,
    ) in result.all():
        if session_date is None:
            continue
        session_day = session_date.date()
        if technical is not None:
            ratings["technical"][session_day] = _as_float(technical)
        if tactical is not None:
            ratings["tactical"][session_day] = _as_float(tactical)
        if mental is not None:
            ratings["psychological"][session_day] = _as_float(mental)
        if attitude is not None:
            ratings["attitude"][session_day] = _as_float(attitude)
        if teamwork is not None:
            ratings["teamwork"][session_day] = _as_float(teamwork)

    return ratings


async def _get_match_feedback(player_id: UUID, db: AsyncSession) -> Dict[str, Dict[date, float]]:
    """Return recent match coach ratings and performance indices."""

    start_dt = datetime.combine(
        date.today() - timedelta(days=WINDOWS["medium_term"]),
        datetime.min.time(),
    )

    coach_stmt = (
        select(Match.match_date, Attendance.coach_rating)
        .join(Match, Match.id == Attendance.match_id)
        .where(Attendance.player_id == player_id)
        .where(Match.match_date >= start_dt)
    )
    coach_result = await db.execute(coach_stmt)
    coach_ratings: Dict[date, float] = {}
    for match_date, rating in coach_result.all():
        if match_date is None or rating is None:
            continue
        coach_ratings[match_date.date()] = _as_float(rating)

    perf_stmt = (
        select(PlayerStats.date, PlayerStats.performance_index)
        .where(PlayerStats.player_id == player_id)
        .where(PlayerStats.date >= start_dt.date())
    )
    perf_result = await db.execute(perf_stmt)
    performance_index: Dict[date, float] = {}
    for stat_date, performance in perf_result.all():
        if stat_date is None or performance is None:
            continue
        performance_index[stat_date] = _as_float(performance)

    return {"coach_rating": coach_ratings, "performance_index": performance_index}


def _moving_avg(series: Dict[date, float], today: date, window: int) -> float:
    start = today - timedelta(days=window)
    values = [v for d, v in series.items() if start <= d <= today]
    return float(np.mean(values)) if values else 0.0


def _compute_acwr(daily_loads: Dict[date, float], today: date) -> float:
    acute = _moving_avg(daily_loads, today, WINDOWS["short_term"])
    chronic = _moving_avg(daily_loads, today, WINDOWS["medium_term"])
    return float(acute / (chronic if chronic > 0 else 1e-6))


async def build_feature_vector(player_id: UUID, db: AsyncSession) -> np.ndarray:
    """
    Construct the feature vector combining load, wellness, coach feedback, and match metrics.
    """

    today = date.today()
    wellness_records = await _fetch_wellness_records(player_id, db)
    daily_loads = await _get_daily_loads(player_id, db)
    sleep_hours = await _get_sleep_history(player_id, db, wellness_records)
    soreness = await _get_soreness_history(player_id, db, wellness_records)
    ratings = await _get_coach_ratings(player_id, db)
    match_feedback = await _get_match_feedback(player_id, db)

    sleep_quality = _series_from_wellness(wellness_records, "sleep_quality")
    fatigue = _series_from_wellness(wellness_records, "fatigue_rating")
    stress = _series_from_wellness(wellness_records, "stress_rating")
    mood = _series_from_wellness(wellness_records, "mood_rating")
    motivation = _series_from_wellness(wellness_records, "motivation_rating")

    acwr = _compute_acwr(daily_loads, today)
    load_short = _moving_avg(daily_loads, today, WINDOWS["short_term"])
    load_medium = _moving_avg(daily_loads, today, WINDOWS["medium_term"])

    sleep_hours_short = _moving_avg(sleep_hours, today, WINDOWS["short_term"])
    sleep_hours_medium = _moving_avg(sleep_hours, today, WINDOWS["medium_term"])
    sleep_quality_short = _moving_avg(sleep_quality, today, WINDOWS["short_term"])

    soreness_short = _moving_avg(soreness, today, WINDOWS["short_term"])
    fatigue_short = _moving_avg(fatigue, today, WINDOWS["short_term"])
    stress_short = _moving_avg(stress, today, WINDOWS["short_term"])
    mood_short = _moving_avg(mood, today, WINDOWS["short_term"])
    motivation_short = _moving_avg(motivation, today, WINDOWS["short_term"])

    tech_med = _moving_avg(ratings["technical"], today, WINDOWS["medium_term"])
    tact_med = _moving_avg(ratings["tactical"], today, WINDOWS["medium_term"])
    psych_med = _moving_avg(ratings["psychological"], today, WINDOWS["medium_term"])
    attitude_med = _moving_avg(ratings["attitude"], today, WINDOWS["medium_term"])
    teamwork_med = _moving_avg(ratings["teamwork"], today, WINDOWS["medium_term"])

    coach_rating_med = _moving_avg(
        match_feedback["coach_rating"], today, WINDOWS["medium_term"]
    )
    performance_med = _moving_avg(
        match_feedback["performance_index"], today, WINDOWS["medium_term"]
    )

    feats = [
        acwr,
        load_short,
        load_medium,
        sleep_hours_short,
        sleep_hours_medium,
        sleep_quality_short,
        soreness_short,
        fatigue_short,
        stress_short,
        mood_short,
        motivation_short,
        tech_med,
        tact_med,
        psych_med,
        attitude_med,
        teamwork_med,
        coach_rating_med,
        performance_med,
    ]

    if len(feats) != INPUT_DIM:
        raise ValueError(
            f"Configured INPUT_DIM={INPUT_DIM} but generated {len(feats)} features"
        )

    return np.array(feats, dtype=float)

