"""
Router ML Wellness – predizioni real-time da dati wellness del giocatore.

Endpoints:
  GET  /api/v1/ml/wellness/{player_id}          predizione oggi
  GET  /api/v1/ml/wellness/history/{player_id}  storico predizioni
  POST /api/v1/ml/wellness/batch                batch prediction in background
  GET  /api/v1/ml/wellness/status               stato del modello
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Annotated, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session, get_session_context
from app.dependencies import get_current_user
from app.ml.core.wellness_feature_engine import (
    FEATURE_NAMES,
    WellnessFeatureEngine,
    compute_performance_score,
)
from app.ml.inference_service import WellnessInferenceService, get_wellness_service
from app.models.ml import MLPrediction, OverloadRiskLevel, ThresholdLevel
from app.models.player import Player
from app.models.user import User

logger = logging.getLogger(__name__)

router = APIRouter(tags=["ML Wellness"])


# ── Response models ─────────────────────────────────────────

class WellnessPredictionResponse(BaseModel):
    player_id: UUID
    prediction_date: datetime
    expected_performance: float
    confidence_lower: float
    confidence_upper: float
    threshold: str
    overload_risk_level: str
    overload_probability: float
    feature_importances: Dict[str, float]
    model_version: str
    features_used: Dict[str, float]


class WellnessHistoryItem(BaseModel):
    prediction_date: datetime
    expected_performance: float
    threshold: str
    overload_risk_level: str
    model_version: str


class ModelStatusResponse(BaseModel):
    model_available: bool
    model_version: Optional[str]
    feature_count: int
    feature_names: List[str]
    message: str


class BatchResponse(BaseModel):
    message: str
    status: str


# ── Endpoints ───────────────────────────────────────────────

@router.get("/wellness/status", response_model=ModelStatusResponse)
async def get_wellness_model_status(
    _: Annotated[User, Depends(get_current_user)],
) -> ModelStatusResponse:
    """Stato del modello WellnessNet."""
    svc = get_wellness_service()
    if svc.is_available:
        version = svc.pytorch_service.pytorch_service.model_version \
            if hasattr(svc.pytorch_service, "pytorch_service") \
            else "wellness-pytorch-1.0.0"
        return ModelStatusResponse(
            model_available=True,
            model_version="wellness-pytorch-1.0.0",
            feature_count=len(FEATURE_NAMES),
            feature_names=FEATURE_NAMES,
            message="Modello caricato e pronto",
        )
    return ModelStatusResponse(
        model_available=False,
        model_version=None,
        feature_count=len(FEATURE_NAMES),
        feature_names=FEATURE_NAMES,
        message="Modello non disponibile. Eseguire: python scripts/train_from_db.py",
    )


@router.get("/wellness/{player_id}", response_model=WellnessPredictionResponse)
async def predict_player_wellness(
    player_id: UUID,
    _: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    background_tasks: BackgroundTasks,
) -> WellnessPredictionResponse:
    """
    Predice performance e overload risk per un giocatore usando i dati wellness reali.

    Estrae le ultime 7/28 giorni di dati dal DB, esegue inferenza PyTorch
    e salva la predizione in background.
    """
    # Verifica giocatore
    player = await session.get(Player, player_id)
    if player is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Giocatore non trovato")

    # Verifica modello disponibile
    svc = get_wellness_service()
    if not svc.is_available:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Modello ML non disponibile. Eseguire: python scripts/train_from_db.py",
        )

    # Estrai features dal DB
    engine = WellnessFeatureEngine()
    features = await engine.extract_for_player(session, player_id)

    # Predici
    try:
        result = svc.predict(features)
    except Exception as exc:
        logger.error(f"Errore inference player {player_id}: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Errore durante la predizione ML",
        )

    now = datetime.now(timezone.utc)

    # Salva predizione in background (non bloccare la risposta)
    background_tasks.add_task(
        _save_prediction,
        player_id=player.id,
        organization_id=player.organization_id,
        result=result,
        features=features,
        now=now,
    )

    return WellnessPredictionResponse(
        player_id=player_id,
        prediction_date=now,
        expected_performance=result.expected_performance,
        confidence_lower=result.confidence_lower,
        confidence_upper=result.confidence_upper,
        threshold=result.threshold.value,
        overload_risk_level=result.overload_risk_level.value,
        overload_probability=result.overload_probability,
        feature_importances=result.feature_importances,
        model_version=result.model_version,
        features_used=features,
    )


@router.get("/wellness/history/{player_id}", response_model=List[WellnessHistoryItem])
async def get_wellness_prediction_history(
    player_id: UUID,
    _: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    limit: int = Query(default=30, ge=1, le=100),
) -> List[WellnessHistoryItem]:
    """Storico delle predizioni wellness per un giocatore."""
    player = await session.get(Player, player_id)
    if player is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Giocatore non trovato")

    query = (
        select(MLPrediction)
        .where(
            MLPrediction.player_id == player_id,
            MLPrediction.model_version.like("wellness-%"),
        )
        .order_by(MLPrediction.prediction_date.desc())
        .limit(limit)
    )
    result = await session.execute(query)
    predictions = result.scalars().all()

    return [
        WellnessHistoryItem(
            prediction_date=p.prediction_date,
            expected_performance=p.expected_performance,
            threshold=p.threshold.value if hasattr(p.threshold, "value") else str(p.threshold),
            overload_risk_level=p.overload_risk_level.value if hasattr(p.overload_risk_level, "value") else str(p.overload_risk_level),
            model_version=p.model_version,
        )
        for p in predictions
    ]


@router.post("/wellness/batch", response_model=BatchResponse)
async def trigger_batch_predictions(
    _: Annotated[User, Depends(get_current_user)],
    background_tasks: BackgroundTasks,
) -> BatchResponse:
    """
    Avvia batch prediction in background per tutti i giocatori attivi.

    Richiede che il modello sia già addestrato (train_from_db.py).
    """
    svc = get_wellness_service()
    if not svc.is_available:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Modello ML non disponibile. Eseguire prima: python scripts/train_from_db.py",
        )

    background_tasks.add_task(_run_batch_background)

    return BatchResponse(
        message="Batch prediction avviata in background",
        status="running",
    )


# ── Background helpers ───────────────────────────────────────

async def _save_prediction(
    player_id: UUID,
    organization_id: UUID,
    result,
    features: dict,
    now: datetime,
) -> None:
    """Salva la predizione in ml_predictions usando una sessione dedicata."""

    _threshold_map = {
        ThresholdLevel.GROWING:   "in_crescita",
        ThresholdLevel.NEUTRAL:   "neutro",
        ThresholdLevel.ATTENTION: "attenzione",
    }
    _risk_map = {
        OverloadRiskLevel.LOW:    "low",
        OverloadRiskLevel.MEDIUM: "medium",
        OverloadRiskLevel.HIGH:   "high",
    }

    threshold_val = _threshold_map.get(result.threshold, "neutro")
    risk_val      = _risk_map.get(result.overload_risk_level, "low")

    fat  = features.get("fatigue_7d", 5.0)
    mood = features.get("mood_7d",    5.0)
    acwr = features.get("acwr",       1.0)
    slh  = features.get("sleep_hours_7d", 7.0)

    nl_parts = []
    if 0.8 <= acwr <= 1.3:
        nl_parts.append(f"carico ottimale (ACWR {acwr:.2f})")
    elif acwr > 1.5:
        nl_parts.append(f"carico eccessivo (ACWR {acwr:.2f})")
    if slh >= 7.5:
        nl_parts.append(f"buon recupero ({slh:.1f}h sonno)")
    if fat >= 7:
        nl_parts.append("affaticamento elevato")

    nl_text = (
        f"Performance {'in crescita' if result.threshold == ThresholdLevel.GROWING else 'nella norma'}"
        + (f": {', '.join(nl_parts[:2])}." if nl_parts else ".")
    )
    prediction_date = now.replace(tzinfo=None) if now.tzinfo is not None else now

    try:
        async with get_session_context() as session:
            pred = MLPrediction(
                id=uuid.uuid4(),
                player_id=player_id,
                prediction_date=prediction_date,
                expected_performance=result.expected_performance,
                confidence_lower=result.confidence_lower,
                confidence_upper=result.confidence_upper,
                threshold=threshold_val,
                overload_risk_level=risk_val,
                overload_probability=result.overload_probability,
                overload_confidence_lower=max(0.0, result.overload_probability - 0.1),
                overload_confidence_upper=min(1.0, result.overload_probability + 0.1),
                model_version=result.model_version,
                model_health="OK",
                feature_importances=result.feature_importances,
                local_contributions=result.feature_importances,
                natural_language_explanation=nl_text,
                organization_id=organization_id,
            )
            session.add(pred)
    except Exception as exc:
        logger.warning(f"Impossibile salvare predizione per {player_id}: {exc}")


def _run_batch_background() -> None:
    """Esegue batch_predict come subprocess sincrono."""
    import subprocess, sys
    try:
        result = subprocess.run(
            [sys.executable, "scripts/batch_predict.py"],
            capture_output=True, text=True, timeout=300,
        )
        if result.returncode == 0:
            logger.info("Batch prediction completata con successo")
        else:
            logger.error(f"Batch prediction fallita:\n{result.stderr}")
    except Exception as exc:
        logger.error(f"Errore avvio batch prediction: {exc}")
