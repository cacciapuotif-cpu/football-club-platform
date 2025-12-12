"""
PyTorch-based Youth Performance Predictor with Explainability.
Multi-task neural network for performance and growth prediction.
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np

logger = logging.getLogger(__name__)

# Import PyTorch predictor
from app.ml.models.performance_pytorch import (
    YouthPerformancePyTorchPredictor,
    MODEL_VERSION,
    MODEL_FILENAME,
    FEATURE_NAMES
)


class YouthPerformancePredictor:
    """
    PyTorch-powered predictor for youth player performance and development.
    Wrapper class maintaining backward compatibility with existing code.
    """

    def __init__(self):
        """Initialize PyTorch-based predictor."""
        model_dir = Path(__file__).parent
        model_path = model_dir / MODEL_FILENAME

        self.pytorch_predictor = YouthPerformancePyTorchPredictor(
            model_path if model_path.exists() else None
        )

        self.is_trained = self.pytorch_predictor.is_trained
        self.last_training_date = self.pytorch_predictor.last_training_date
        self.feature_names = FEATURE_NAMES

    def initialize_model(self):
        """Initialize PyTorch model (no-op, already initialized in __init__)."""
        logger.info("PyTorch model already initialized")

    def prepare_features(self, feature_dict: Dict) -> np.ndarray:
        """Prepare features for the model."""
        return self.pytorch_predictor.prepare_features(feature_dict)

    def predict(self, feature_dict: Dict) -> Dict:
        """
        Make prediction using PyTorch model.

        Returns:
            Dictionary with predictions, explanations, and recommendations
        """
        return self.pytorch_predictor.predict(feature_dict)

    def train(self, training_data: List[Tuple[Dict, List]]):
        """
        Train PyTorch model on historical data.

        Args:
            training_data: List of (feature_dict, [perf_7d, perf_30d, growth, injury])
        """
        if not training_data:
            logger.warning("No training data provided")
            return

        logger.info(f"Training PyTorch model on {len(training_data)} samples")

        # Train PyTorch model
        metrics = self.pytorch_predictor.train(training_data, epochs=200, batch_size=32)

        # Update status
        self.is_trained = self.pytorch_predictor.is_trained
        self.last_training_date = self.pytorch_predictor.last_training_date

        # Save model
        model_dir = Path(__file__).parent
        model_path = model_dir / MODEL_FILENAME
        self.pytorch_predictor.save_model(model_path)

        logger.info(f"PyTorch model trained and saved: {metrics}")

    def _generate_explanation(self, features: Dict, predictions: List) -> Dict:
        """Delegate to PyTorch predictor."""
        # This method is kept for backward compatibility but not used
        # The PyTorch predictor handles explanations internally
        return {
            "primary_factors": [],
            "growth_insights": [],
            "risk_factors": []
        }

    def _generate_recommendations(self, features: Dict, predictions: List) -> List[str]:
        """Delegate to PyTorch predictor."""
        # This method is kept for backward compatibility but not used
        return []

    def _calculate_confidence(self, features: Dict) -> float:
        """Delegate to PyTorch predictor."""
        # This method is kept for backward compatibility but not used
        return 0.85

    def _get_default_prediction(self) -> Dict:
        """Get default prediction from PyTorch model."""
        return self.pytorch_predictor._get_default_prediction()

    def get_model_info(self) -> Dict:
        """Get PyTorch model information."""
        return self.pytorch_predictor.get_model_info()
