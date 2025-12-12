"""
Router for player progress multi-task ML endpoint.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.ml.player_progress.inference import predict_player_progress
from app.ml.player_progress.seed_demo import seed_demo_data
from app.models.player import Player
from app.models.player_training_stats import PlayerTrainingStats
from app.models.session import TrainingSession
from app.models.wellness import WellnessData

router = APIRouter(tags=["ML Player Progress"])


@router.get("/player-progress/health")
async def get_player_progress_health():
    """
    Health check for the multi-task player progress ML framework.
    
    Returns:
    - torch_available: whether PyTorch is installed
    - model_architecture: confirmation that PlayerMultiTaskNet is accessible
    - config_status: INPUT_DIM and other key config values
    - model_file_exists: whether trained weights are available at MODEL_PATH
    """
    from pathlib import Path
    
    try:
        import torch
        torch_available = True
        torch_version = torch.__version__
        cuda_available = torch.cuda.is_available()
    except ImportError:
        torch_available = False
        torch_version = None
        cuda_available = False
    
    from app.ml.player_progress.config import INPUT_DIM, HIDDEN_DIM, MODEL_PATH, PROGRESS_LABELS
    
    model_architecture_ok = True
    try:
        from app.ml.player_progress.model import PlayerMultiTaskNet
        # Try to instantiate to verify no import errors
        _ = PlayerMultiTaskNet(INPUT_DIM, HIDDEN_DIM)
    except Exception as e:
        model_architecture_ok = False
    
    model_file_exists = Path(MODEL_PATH).exists()
    
    return {
        "status": "ok" if torch_available and model_architecture_ok else "degraded",
        "torch_available": torch_available,
        "torch_version": torch_version,
        "cuda_available": cuda_available,
        "model_architecture_ok": model_architecture_ok,
        "model_file_exists": model_file_exists,
        "model_path": MODEL_PATH,
        "config": {
            "INPUT_DIM": INPUT_DIM,
            "HIDDEN_DIM": HIDDEN_DIM,
            "PROGRESS_LABELS": PROGRESS_LABELS,
        },
        "inference_mode": "pytorch" if (torch_available and model_file_exists) else "fallback",
        "message": (
            "PyTorch model ready" if (torch_available and model_file_exists)
            else "Using fallback inference (PyTorch unavailable or model not trained)"
        ),
    }


@router.get("/player-progress/{player_id}")
async def get_player_progress(player_id: UUID, db: AsyncSession = Depends(get_session)):
    player = await db.get(Player, player_id)
    if player is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Player {player_id} not found",
        )

    try:
        result = await predict_player_progress(player_id, db)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Feature configuration error: {exc}",
        ) from exc

    return result


@router.post("/seed-demo-data")
async def seed_demo_dataset(db: AsyncSession = Depends(get_session)):
    """
    Populate demo player progress data (training load, wellness, matches).
    """

    summary = await seed_demo_data(db)
    return summary


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return float(max(low, min(high, value)))


async def _fetch_training_stats_map(
    db: AsyncSession, player_id: UUID, start_dt: datetime
) -> dict[date, list[dict]]:
    stmt = (
        select(
            TrainingSession.session_date,
            PlayerTrainingStats.technical_rating,
            PlayerTrainingStats.tactical_execution,
            PlayerTrainingStats.mental_focus,
            PlayerTrainingStats.injury_concern,
            PlayerTrainingStats.recommended_rest,
        )
        .join(
            TrainingSession,
            TrainingSession.id == PlayerTrainingStats.training_session_id,
        )
        .where(PlayerTrainingStats.player_id == player_id)
        .where(TrainingSession.session_date >= start_dt)
    )
    result = await db.execute(stmt)
    stats_map: dict[date, list[dict]] = {}
    for row in result:
        session_dt: datetime | None = row.session_date
        if session_dt is None:
            continue
        session_day = session_dt.date()
        stats_map.setdefault(session_day, []).append(
            {
                "technical": row.technical_rating,
                "tactical": row.tactical_execution,
                "psychological": row.mental_focus,
                "injury_concern": row.injury_concern,
                "recommended_rest": row.recommended_rest,
            }
        )
    return stats_map


async def _fetch_wellness_map(
    db: AsyncSession, player_id: UUID, start_day: date
) -> dict[date, list[dict]]:
    stmt = (
        select(
            WellnessData.date,
            WellnessData.doms_rating,
            WellnessData.fatigue_rating,
            WellnessData.training_load,
            WellnessData.sleep_hours,
        )
        .where(WellnessData.player_id == player_id)
        .where(WellnessData.date >= start_day)
    )
    result = await db.execute(stmt)
    wellness_map: dict[date, list[dict]] = {}
    for row in result:
        if row.date is None:
            continue
        wellness_map.setdefault(row.date, []).append(
            {
                "soreness": row.doms_rating,
                "fatigue": row.fatigue_rating,
                "load": row.training_load,
                "sleep": row.sleep_hours,
            }
        )
    return wellness_map


def _avg(values: list[float | None]) -> float | None:
    clean = [float(v) for v in values if v is not None]
    if not clean:
        return None
    return sum(clean) / len(clean)


def _compute_injury_probability(
    stats_entries: list[dict],
    wellness_entries: list[dict],
    default: float = 0.2,
) -> float:
    if stats_entries and any(
        e.get("injury_concern") or e.get("recommended_rest") for e in stats_entries
    ):
        return 0.8

    prob = default
    soreness_avg = _avg([entry.get("soreness") for entry in wellness_entries])
    fatigue_avg = _avg([entry.get("fatigue") for entry in wellness_entries])
    load_avg = _avg([entry.get("load") for entry in wellness_entries])
    sleep_avg = _avg([entry.get("sleep") for entry in wellness_entries])

    if soreness_avg is not None and soreness_avg >= 7:
        prob += 0.15
    if fatigue_avg is not None and fatigue_avg >= 7:
        prob += 0.1
    if load_avg is not None and load_avg >= 500:
        prob += 0.15
    if sleep_avg is not None and sleep_avg < 6:
        prob += 0.1

    return _clamp(prob)


def _index_from_ratings(entries: list[dict], key: str, fallback: float) -> float:
    values = [entry.get(key) for entry in entries if entry.get(key) is not None]
    if not values:
        return fallback
    avg_value = sum(values) / len(values)
    return _clamp(avg_value / 10.0)


@router.get("/player-progress/history/{player_id}")
async def get_player_progress_history(
    player_id: UUID,
    days: int = Query(60, ge=7, le=120),
    db: AsyncSession = Depends(get_session),
):
    player = await db.get(Player, player_id)
    if player is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Player {player_id} not found",
        )

    today = date.today()
    start_day = today - timedelta(days=days - 1)
    start_dt = datetime.combine(start_day, datetime.min.time())

    stats_map = await _fetch_training_stats_map(db, player_id, start_dt)
    wellness_map = await _fetch_wellness_map(db, player_id, start_day)

    history: list[dict] = []
    last_tech = last_tact = last_psych = 0.5

    for offset in range(days):
        current_day = start_day + timedelta(days=offset)
        stats_entries = stats_map.get(current_day, [])
        wellness_entries = wellness_map.get(current_day, [])

        tech_index = (
            _index_from_ratings(stats_entries, "technical", last_tech)
            if stats_entries
            else last_tech
        )
        tact_index = (
            _index_from_ratings(stats_entries, "tactical", last_tact)
            if stats_entries
            else last_tact
        )
        psych_index = (
            _index_from_ratings(stats_entries, "psychological", last_psych)
            if stats_entries
            else last_psych
        )

        injury_probability = _compute_injury_probability(stats_entries, wellness_entries)

        history.append(
            {
                "date": current_day.isoformat(),
                "injury_probability": injury_probability,
                "technical_index": tech_index,
                "tactical_index": tact_index,
                "psychological_index": psych_index,
            }
        )

        last_tech, last_tact, last_psych = tech_index, tact_index, psych_index

    return {
        "player_id": str(player_id),
        "days": days,
        "history": history,
    }

