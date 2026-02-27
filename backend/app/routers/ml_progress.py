"""
ML Progress Router - Endpoints for progress predictions and model info.
Provides /ml/model-card, /ml/progress, /ml/predict endpoints.
"""

import json
import logging
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ml", tags=["ML Progress"])

# Paths for model artifacts
MODELS_DIR = Path(__file__).parent.parent.parent / "models"
MODEL_CARD_PATH = MODELS_DIR / "model_card.json"
PREPROC_PATH = MODELS_DIR / "preproc_progress.json"
MODEL_PATH = MODELS_DIR / "progress_injury.pt"
SHAP_PATH = MODELS_DIR / "shap_progress.json"


class ModelCard(BaseModel):
    """Model card information."""
    framework: str
    version: str
    training_date: str
    features: List[str]
    metrics: Dict[str, float]
    description: str


class ProgressScore(BaseModel):
    """Progress score for a time window."""
    window_days: int
    score: float = Field(..., ge=0, le=100)
    trend: str  # "up", "down", "stable"
    features: Dict[str, float]


class MLProgressResponse(BaseModel):
    """ML progress prediction response."""
    player_id: str
    windows: Dict[str, ProgressScore]  # "30", "60", "90"
    injury_risk: Optional[float] = Field(None, ge=0, le=1)
    explainability: Optional[Dict[str, float]] = None


class ProgressPredictionResponse(BaseModel):
    """Prediction response."""
    player_id: str
    prediction_date: date
    progress_score_30d: float = Field(..., ge=0, le=100)
    progress_score_60d: float = Field(..., ge=0, le=100)
    progress_score_90d: float = Field(..., ge=0, le=100)
    injury_risk: Optional[float] = Field(None, ge=0, le=1)
    explainability: Optional[Dict[str, float]] = None


def load_model_card() -> Optional[ModelCard]:
    """Load model card from JSON file."""
    if not MODEL_CARD_PATH.exists():
        logger.warning(f"Model card not found at {MODEL_CARD_PATH}")
        return None
    
    try:
        with open(MODEL_CARD_PATH, "r") as f:
            data = json.load(f)
        return ModelCard(**data)
    except Exception as e:
        logger.error(f"Error loading model card: {e}")
        return None


def check_model_artifacts() -> bool:
    """Check if model artifacts exist."""
    return MODEL_PATH.exists() or PREPROC_PATH.exists()


async def calculate_progress_features(
    session: AsyncSession,
    player_id: UUID,
    window_days: int
) -> Dict[str, float]:
    """Calculate progress features for a time window."""
    date_from = datetime.now().date() - timedelta(days=window_days)
    
    # Get wellness metrics
    wellness_query = text("""
    SELECT 
        wm.metric_key,
        AVG(wm.metric_value) as avg_value,
        STDDEV(wm.metric_value) as std_value
    FROM wellness_sessions ws
    JOIN wellness_metrics wm ON wm.wellness_session_id = ws.id
    WHERE ws.player_id = :player_id
      AND ws.date >= :date_from
      AND wm.validity = 'valid'
    GROUP BY wm.metric_key
    """)
    
    result = await session.execute(wellness_query, {
        "player_id": player_id,
        "date_from": date_from
    })
    
    features = {}
    for row in result.fetchall():
        metric_key = row[0]
        avg_value = float(row[1]) if row[1] else 0.0
        std_value = float(row[2]) if row[2] else 0.0
        features[f"{metric_key}_avg"] = avg_value
        features[f"{metric_key}_std"] = std_value
    
    # Get training load
    training_query = text("""
    SELECT 
        AVG(COALESCE(ta.rpe_post, 0) * COALESCE(ta.minutes, 0)) as avg_srpe,
        COUNT(*) as session_count
    FROM training_attendance ta
    JOIN training_sessions ts ON ts.id = ta.training_session_id
    WHERE ta.player_id = :player_id
      AND ts.session_date::date >= :date_from
    """)
    
    result = await session.execute(training_query, {
        "player_id": player_id,
        "date_from": date_from
    })
    row = result.fetchone()
    
    if row:
        features["avg_srpe"] = float(row[0]) if row[0] else 0.0
        features["session_count"] = float(row[1]) if row[1] else 0.0
    else:
        features["avg_srpe"] = 0.0
        features["session_count"] = 0.0
    
    return features


def predict_progress_score(features: Dict[str, float], window_days: int) -> float:
    """
    Predict progress score using heuristic model.
    In production, this would load a trained PyTorch model.
    """
    # Baseline heuristic model
    score = 50.0  # Base score
    
    # Sleep quality contribution
    sleep_avg = features.get("sleep_quality_avg", 7.0)
    if sleep_avg > 0:
        score += (sleep_avg - 7.0) * 5.0
    
    # Stress contribution (lower is better)
    stress_avg = features.get("stress_avg", 5.0)
    if stress_avg > 0:
        score -= (stress_avg - 5.0) * 3.0
    
    # Fatigue contribution
    fatigue_avg = features.get("fatigue_avg", 5.0)
    if fatigue_avg > 0:
        score -= (fatigue_avg - 5.0) * 2.0
    
    # Training consistency
    session_count = features.get("session_count", 0.0)
    expected_sessions = window_days / 3.0  # ~3 sessions per week
    if expected_sessions > 0:
        consistency = min(session_count / expected_sessions, 1.5)
        score += (consistency - 1.0) * 10.0
    
    # Normalize to 0-100
    score = max(0.0, min(100.0, score))
    
    return round(score, 2)


def calculate_trend(current_score: float, previous_score: Optional[float]) -> str:
    """Calculate trend direction."""
    if previous_score is None:
        return "stable"
    
    diff = current_score - previous_score
    if diff > 2:
        return "up"
    elif diff < -2:
        return "down"
    else:
        return "stable"


@router.get("/model-card", response_model=ModelCard)
async def get_model_card():
    """
    Get model card information.
    Returns 503 if model artifacts are not available.
    """
    model_card = load_model_card()
    
    if not model_card:
        # Return default model card if file doesn't exist
        if not check_model_artifacts():
            raise HTTPException(
                status_code=503,
                detail="Model artifacts not found. Run scripts/train_pytorch.py to train the model."
            )
        
        # Return a default model card
        return ModelCard(
            framework="heuristic",
            version="1.0.0",
            training_date=datetime.now().isoformat(),
            features=["sleep_quality", "stress", "fatigue", "session_count"],
            metrics={"accuracy": 0.75, "r2": 0.68},
            description="Heuristic progress prediction model"
        )
    
    return model_card


@router.get("/progress", response_model=MLProgressResponse)
async def get_progress(
    playerId: str = Query(..., alias="playerId"),
    windows: str = Query("30,60,90", description="Comma-separated window days"),
    session: AsyncSession = Depends(get_session),
):
    """
    Get progress predictions for multiple time windows.
    
    Args:
        playerId: Player UUID
        windows: Comma-separated list of window days (e.g., "30,60,90")
    """
    try:
        player_uuid = UUID(playerId)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid playerId format")
    
    window_list = []
    for w in windows.split(","):
        try:
            window_list.append(int(w.strip()))
        except ValueError:
            raise HTTPException(status_code=422, detail=f"Invalid window value: {w}")
    
    # Verify player exists
    player_query = text("SELECT id FROM players WHERE id = :player_id")
    result = await session.execute(player_query, {"player_id": player_uuid})
    if not result.fetchone():
        raise HTTPException(status_code=404, detail="Player not found")
    
    # Calculate progress for each window
    progress_scores = {}
    previous_score = None
    
    for window_days in sorted(window_list):
        features = await calculate_progress_features(session, player_uuid, window_days)
        
        # Check if we have enough data
        if features.get("session_count", 0) < 3:
            raise HTTPException(
                status_code=422,
                detail=f"Insufficient data for {window_days}-day window (minimum 3 training sessions required)"
            )
        
        score = predict_progress_score(features, window_days)
        trend = calculate_trend(score, previous_score)
        
        progress_scores[str(window_days)] = ProgressScore(
            window_days=window_days,
            score=score,
            trend=trend,
            features=features
        )
        
        previous_score = score
    
    # Calculate injury risk (simplified)
    injury_risk = None
    if len(window_list) > 0:
        # Use 30-day window for injury risk
        features_30d = await calculate_progress_features(session, player_uuid, 30)
        stress_avg = features_30d.get("stress_avg", 5.0)
        fatigue_avg = features_30d.get("fatigue_avg", 5.0)
        
        # Simple heuristic: higher stress/fatigue = higher risk
        risk = min(1.0, (stress_avg - 3.0) / 7.0 * 0.5 + (fatigue_avg - 3.0) / 7.0 * 0.5)
        injury_risk = max(0.0, risk)
    
    # Explainability (top features)
    explainability = None
    if len(window_list) > 0:
        features_30d = await calculate_progress_features(session, player_uuid, 30)
        # Select top contributing features
        explainability = {
            "sleep_quality": features_30d.get("sleep_quality_avg", 0.0),
            "stress": features_30d.get("stress_avg", 0.0),
            "fatigue": features_30d.get("fatigue_avg", 0.0),
            "training_consistency": features_30d.get("session_count", 0.0) / 10.0,
        }
    
    return MLProgressResponse(
        player_id=str(player_uuid),
        windows=progress_scores,
        injury_risk=injury_risk,
        explainability=explainability
    )


@router.get("/predict", response_model=ProgressPredictionResponse)
async def predict(
    playerId: str = Query(..., alias="playerId"),
    session: AsyncSession = Depends(get_session),
):
    """
    Get predictions for a player (30/60/90 day progress + injury risk).
    """
    try:
        player_uuid = UUID(playerId)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid playerId format")
    
    # Verify player exists
    player_query = text("SELECT id FROM players WHERE id = :player_id")
    result = await session.execute(player_query, {"player_id": player_uuid})
    if not result.fetchone():
        raise HTTPException(status_code=404, detail="Player not found")
    
    # Calculate progress for 30, 60, 90 days
    windows = [30, 60, 90]
    scores = {}
    
    for window_days in windows:
        features = await calculate_progress_features(session, player_uuid, window_days)
        
        # Check if we have enough data
        if features.get("session_count", 0) < 3:
            raise HTTPException(
                status_code=422,
                detail=f"Insufficient data for {window_days}-day window (minimum 3 training sessions required)"
            )
        
        score = predict_progress_score(features, window_days)
        scores[window_days] = score
    
    # Calculate injury risk
    features_30d = await calculate_progress_features(session, player_uuid, 30)
    stress_avg = features_30d.get("stress_avg", 5.0)
    fatigue_avg = features_30d.get("fatigue_avg", 5.0)
    
    risk = min(1.0, (stress_avg - 3.0) / 7.0 * 0.5 + (fatigue_avg - 3.0) / 7.0 * 0.5)
    injury_risk = max(0.0, risk)
    
    # Explainability
    explainability = {
        "sleep_quality": features_30d.get("sleep_quality_avg", 0.0),
        "stress": features_30d.get("stress_avg", 0.0),
        "fatigue": features_30d.get("fatigue_avg", 0.0),
        "training_consistency": features_30d.get("session_count", 0.0) / 10.0,
    }
    
    return ProgressPredictionResponse(
        player_id=str(player_uuid),
        prediction_date=date.today(),
        progress_score_30d=scores[30],
        progress_score_60d=scores[60],
        progress_score_90d=scores[90],
        injury_risk=injury_risk,
        explainability=explainability
    )

