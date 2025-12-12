"""
Inference for multi-task player progress framework.
"""

from __future__ import annotations

from typing import Any, Dict, List
from uuid import UUID

import numpy as np
try:
    import torch
except ModuleNotFoundError:  # pragma: no cover - fallback handled below
    torch = None  # type: ignore[assignment]

if torch is not None:  # pragma: no branch - only evaluated at import time
    from .model import PlayerMultiTaskNet
else:  # pragma: no cover - executed when torch is unavailable
    PlayerMultiTaskNet = None  # type: ignore[assignment]

from sqlalchemy.ext.asyncio import AsyncSession

from .config import INPUT_DIM, MODEL_PATH, PROGRESS_LABELS
from .features import build_feature_vector

_model: Any | None = None


def _load_model() -> Any | None:
    global _model

    if torch is None or PlayerMultiTaskNet is None:
        return None

    if _model is None:
        torch.manual_seed(42)
        model = PlayerMultiTaskNet(INPUT_DIM)
        try:
            state = torch.load(MODEL_PATH, map_location="cpu")
            model.load_state_dict(state)
        except FileNotFoundError:
            pass

        model.eval()
        _model = model

    return _model


def _classify(probs: List[float]) -> str:
    idx = int(np.argmax(probs))
    return PROGRESS_LABELS.get(idx, "unknown")


def _fallback_probs(offset: float) -> List[float]:
    logits = np.array([offset, 0.0, -offset], dtype=float)
    logits -= np.max(logits)
    exp = np.exp(logits)
    probs = exp / exp.sum()
    return probs.tolist()


def _fallback_response(player_id: UUID, feats: np.ndarray) -> Dict[str, Any]:
    baseline = float(np.clip(np.mean(feats) / 10.0 if feats.size else 0.0, -3.0, 3.0))
    injury_prob = float(1.0 / (1.0 + np.exp(-baseline)))
    tech_offset = float(np.clip(feats[11] / 10.0, -3.0, 3.0)) if feats.size > 11 else baseline
    tact_offset = float(np.clip(feats[12] / 10.0, -3.0, 3.0)) if feats.size > 12 else baseline
    psych_offset = float(np.clip(feats[13] / 10.0, -3.0, 3.0)) if feats.size > 13 else baseline

    technical_probs = _fallback_probs(tech_offset)
    tactical_probs = _fallback_probs(tact_offset)
    psych_probs = _fallback_probs(psych_offset)

    injury_level = (
        "green" if injury_prob < 0.33 else "yellow" if injury_prob < 0.66 else "red"
    )

    return {
        "player_id": str(player_id),
        "injury": {"probability": injury_prob, "level": injury_level},
        "technical": {"class": _classify(technical_probs), "probabilities": technical_probs},
        "tactical": {"class": _classify(tactical_probs), "probabilities": tactical_probs},
        "psychological": {
            "class": _classify(psych_probs),
            "probabilities": psych_probs,
        },
    }


async def predict_player_progress(player_id: UUID, db: AsyncSession) -> Dict[str, Any]:
    feats = await build_feature_vector(player_id, db)

    model = _load_model()
    if torch is None or model is None:
        return _fallback_response(player_id, feats)

    x = torch.tensor(feats, dtype=torch.float32).unsqueeze(0)

    with torch.no_grad():
        out = model(x)

        injury_prob = torch.sigmoid(out["injury_logit"]).item()
        technical_probs = torch.softmax(out["technical_logits"], dim=1)[0].tolist()
        tactical_probs = torch.softmax(out["tactical_logits"], dim=1)[0].tolist()
        psych_probs = torch.softmax(out["psych_logits"], dim=1)[0].tolist()

    injury_level = (
        "green" if injury_prob < 0.33 else "yellow" if injury_prob < 0.66 else "red"
    )

    return {
        "player_id": str(player_id),
        "injury": {
            "probability": injury_prob,
            "level": injury_level,
        },
        "technical": {
            "class": _classify(technical_probs),
            "probabilities": technical_probs,
        },
        "tactical": {
            "class": _classify(tactical_probs),
            "probabilities": tactical_probs,
        },
        "psychological": {
            "class": _classify(psych_probs),
            "probabilities": psych_probs,
        },
    }

