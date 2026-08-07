"""PyTorch-based inference utilities for readiness prediction."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List

from app.models.ml import OverloadRiskLevel, ThresholdLevel

logger = logging.getLogger(__name__)


@dataclass
class PredictionResult:
    expected_performance: float
    confidence_lower: float
    confidence_upper: float
    overload_probability: float
    overload_risk_level: OverloadRiskLevel
    threshold: ThresholdLevel
    feature_importances: Dict[str, float]
    model_version: str


def _model_dir() -> Path:
    """Return the directory where models are persisted."""
    return Path(__file__).resolve().parent / "models"


def _pytorch_model_path() -> Path:
    """Path to PyTorch readiness model."""
    return _model_dir() / "readiness_pytorch.pt"


class ReadinessInferenceService:
    """PyTorch-based singleton service for readiness prediction."""

    _instance: "ReadinessInferenceService | None" = None

    def __init__(self):
        from app.ml.models.readiness_pytorch import ReadinessPyTorchService

        model_path = _pytorch_model_path()

        # Initialize PyTorch service
        self.pytorch_service = ReadinessPyTorchService(model_path if model_path.exists() else None)

        # Train if model doesn't exist
        if not model_path.exists():
            logger.info("PyTorch model not found - training new model")
            self._train_and_save()

        logger.info(f"ReadinessInferenceService initialized with PyTorch backend")

    def _train_and_save(self):
        """Train and save PyTorch model with synthetic data."""
        import numpy as np

        # Generate synthetic training data
        rng = np.random.default_rng(42)
        n_samples = 2000

        age_years = rng.uniform(15, 35, size=n_samples)
        position_code = rng.integers(0, 4, size=n_samples)
        session_load = rng.uniform(200, 900, size=n_samples)
        wellness_score = rng.uniform(40, 95, size=n_samples)

        X = np.column_stack([age_years, position_code, session_load, wellness_score])

        # Target: performance influenced by features
        base = (
            65
            - 0.8 * (age_years - 24)
            - 3.5 * position_code
            + 0.03 * session_load
            + 0.6 * wellness_score
        )
        noise = rng.normal(0, 5, size=n_samples)
        y = np.clip(base + noise, 0, 100)

        # Train PyTorch model
        metrics = self.pytorch_service.train(X, y, epochs=100, batch_size=32)
        logger.info(f"PyTorch model trained: {metrics}")

        # Save model
        model_path = _pytorch_model_path()
        self.pytorch_service.save_model(model_path)

    @classmethod
    def instance(cls) -> "ReadinessInferenceService":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def predict(self, feature_map: Dict[str, float]) -> PredictionResult:
        """Make prediction using PyTorch model."""
        result = self.pytorch_service.predict(feature_map)

        # Convert string risk levels to enum
        risk_level_map = {
            "LOW": OverloadRiskLevel.LOW,
            "MEDIUM": OverloadRiskLevel.MEDIUM,
            "HIGH": OverloadRiskLevel.HIGH
        }

        threshold_map = {
            "GROWING": ThresholdLevel.GROWING,
            "NEUTRAL": ThresholdLevel.NEUTRAL,
            "ATTENTION": ThresholdLevel.ATTENTION
        }

        return PredictionResult(
            expected_performance=result["expected_performance"],
            confidence_lower=result["confidence_lower"],
            confidence_upper=result["confidence_upper"],
            overload_probability=result["overload_probability"],
            overload_risk_level=risk_level_map[result["overload_risk_level"]],
            threshold=threshold_map[result["threshold"]],
            feature_importances=result["feature_importances"],
            model_version=result["model_version"],
        )

    def predict_many(self, feature_maps: Iterable[Dict[str, float]]) -> List[PredictionResult]:
        """Make predictions for multiple feature maps."""
        return [self.predict(features) for features in feature_maps]


def ensure_model_ready() -> ReadinessInferenceService:
    """Helper to retrieve the singleton service, training the model if needed."""
    return ReadinessInferenceService.instance()


# ────────────────────────────────────────────────────────────
# WellnessInferenceService  (modello a 10 features reali)
# ────────────────────────────────────────────────────────────

def _wellness_model_path() -> Path:
    """Path al modello WellnessNet addestrato su dati reali."""
    return _model_dir() / "wellness_pytorch.pt"


class WellnessInferenceService:
    """
    Singleton service per predizioni basate su dati wellness reali.

    Carica wellness_pytorch.pt (addestrato da train_from_db.py).
    Se il file non esiste ritorna None – il router gestisce il fallback.
    """

    _instance: "WellnessInferenceService | None" = None

    def __init__(self):
        model_path = _wellness_model_path()
        self._available = False
        self.pytorch_service = None

        try:
            from app.ml.models.wellness_pytorch_model import WellnessPyTorchService
        except ModuleNotFoundError as exc:
            logger.warning(
                "WellnessInferenceService: dipendenza ML non disponibile (%s). "
                "Il modello resta disabilitato finche le dipendenze PyTorch non sono installate.",
                exc.name,
            )
            return

        if not model_path.exists():
            logger.warning(
                "WellnessInferenceService: wellness_pytorch.pt non trovato. "
                "Eseguire 'python scripts/train_from_db.py' per addestrare il modello."
            )
            return

        try:
            self.pytorch_service = WellnessPyTorchService(model_path=model_path)
            self._available = True
            logger.info("WellnessInferenceService: modello caricato da disco")
        except Exception as exc:
            logger.exception("WellnessInferenceService: errore caricamento modello: %s", exc)
            self.pytorch_service = None
            self._available = False

    @classmethod
    def instance(cls) -> "WellnessInferenceService":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def reset(cls) -> None:
        """Ricarica il modello (utile dopo retraining)."""
        cls._instance = None

    @property
    def is_available(self) -> bool:
        return self._available and self.pytorch_service is not None

    def predict(self, feature_map: Dict[str, float]) -> PredictionResult:
        """Predice usando WellnessNet. Solleva RuntimeError se non disponibile."""
        if not self.is_available:
            raise RuntimeError(
                "Modello wellness non disponibile. "
                "Eseguire prima: python scripts/train_from_db.py"
            )
        result = self.pytorch_service.predict(feature_map)

        risk_map = {
            "LOW":    OverloadRiskLevel.LOW,
            "MEDIUM": OverloadRiskLevel.MEDIUM,
            "HIGH":   OverloadRiskLevel.HIGH,
        }
        thr_map = {
            "GROWING":   ThresholdLevel.GROWING,
            "NEUTRAL":   ThresholdLevel.NEUTRAL,
            "ATTENTION": ThresholdLevel.ATTENTION,
        }

        return PredictionResult(
            expected_performance=result["expected_performance"],
            confidence_lower=result["confidence_lower"],
            confidence_upper=result["confidence_upper"],
            overload_probability=result["overload_probability"],
            overload_risk_level=risk_map[result["overload_risk_level"]],
            threshold=thr_map[result["threshold"]],
            feature_importances=result["feature_importances"],
            model_version=result["model_version"],
        )


def get_wellness_service() -> WellnessInferenceService:
    """Restituisce il singleton WellnessInferenceService."""
    return WellnessInferenceService.instance()

