"""
Train all PyTorch models for the Football Club Platform.

This script trains:
1. Readiness prediction model
2. Youth performance prediction model

Usage:
    python scripts/train_pytorch_models.py
"""

import logging
import sys
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

import numpy as np
import torch

# Import directly to avoid circular imports
import importlib.util

def load_module_from_path(module_name: str, file_path: Path):
    """Load a Python module from a file path."""
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module

# Load modules directly
readiness_pytorch_path = backend_dir / "app" / "ml" / "models" / "readiness_pytorch.py"
performance_pytorch_path = backend_dir / "app" / "ml" / "models" / "performance_pytorch.py"

readiness_module = load_module_from_path("readiness_pytorch", readiness_pytorch_path)
performance_module = load_module_from_path("performance_pytorch", performance_pytorch_path)

ReadinessPyTorchService = readiness_module.ReadinessPyTorchService
READINESS_MODEL = readiness_module.MODEL_FILENAME

YouthPerformancePyTorchPredictor = performance_module.YouthPerformancePyTorchPredictor
PERFORMANCE_MODEL = performance_module.MODEL_FILENAME

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def generate_readiness_training_data(n_samples: int = 2000) -> tuple:
    """Generate synthetic training data for readiness model."""
    logger.info(f"Generating {n_samples} samples for readiness model...")

    rng = np.random.default_rng(42)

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

    return X, y


def generate_performance_training_data(n_samples: int = 1500) -> list:
    """Generate synthetic training data for youth performance model."""
    logger.info(f"Generating {n_samples} samples for performance model...")

    rng = np.random.default_rng(42)

    training_data = []

    feature_names = [
        'biological_age_factor', 'load_tolerance_ratio', 'skill_acquisition_rate',
        'decision_making_velocity', 'pressure_performance_ratio',
        'mental_fatigue_resistance', 'potential_gap_score', 'development_trajectory'
    ]

    for _ in range(n_samples):
        # Generate random features (0-1 range)
        features = {feat: float(rng.uniform(0.2, 1.0)) for feat in feature_names}

        # Calculate synthetic targets based on features
        skill_factor = features['skill_acquisition_rate']
        mental_factor = features['mental_fatigue_resistance']
        potential_factor = features['potential_gap_score']
        load_factor = features['load_tolerance_ratio']

        # Performance 7 days (0-100)
        perf_7d = 50 + 30 * skill_factor + 15 * mental_factor - 10 * (1 - potential_factor)
        perf_7d = np.clip(perf_7d + rng.normal(0, 5), 30, 95)

        # Performance 30 days (slightly higher)
        perf_30d = perf_7d + 5 + 10 * features['development_trajectory']
        perf_30d = np.clip(perf_30d + rng.normal(0, 5), 35, 98)

        # Growth potential (0-1)
        growth = potential_factor * features['development_trajectory'] * 0.8
        growth = np.clip(growth + rng.normal(0, 0.1), 0, 1)

        # Injury risk (0-1)
        injury = 0.1 + 0.6 * (1 - mental_factor) + 0.3 * load_factor
        injury = np.clip(injury + rng.normal(0, 0.05), 0, 1)

        targets = [float(perf_7d), float(perf_30d), float(growth), float(injury)]
        training_data.append((features, targets))

    return training_data


def train_readiness_model():
    """Train and save readiness prediction model."""
    logger.info("=" * 80)
    logger.info("TRAINING READINESS PREDICTION MODEL (PyTorch)")
    logger.info("=" * 80)

    # Generate training data
    X, y = generate_readiness_training_data(n_samples=2000)

    # Initialize service
    service = ReadinessPyTorchService()

    # Train model
    logger.info("Training readiness model...")
    metrics = service.train(X, y, epochs=150, batch_size=32)

    logger.info(f"Training complete!")
    logger.info(f"  MAE: {metrics['mae']:.2f}")
    logger.info(f"  RMSE: {metrics['rmse']:.2f}")
    logger.info(f"  R²: {metrics['r2']:.3f}")
    logger.info(f"  Final Loss: {metrics['final_loss']:.4f}")

    # Save model
    model_dir = backend_dir / "app" / "ml" / "models"
    model_dir.mkdir(parents=True, exist_ok=True)
    model_path = model_dir / READINESS_MODEL

    service.save_model(model_path)
    logger.info(f"Model saved to: {model_path}")

    # Test prediction
    logger.info("\nTesting model with sample prediction...")
    test_features = {
        "age_years": 22.0,
        "position_code": 2.0,
        "session_load": 650.0,
        "wellness_score": 75.0
    }

    prediction = service.predict(test_features)
    logger.info(f"Sample prediction: {prediction}")

    return metrics


def train_performance_model():
    """Train and save youth performance prediction model."""
    logger.info("\n" + "=" * 80)
    logger.info("TRAINING YOUTH PERFORMANCE MODEL (PyTorch)")
    logger.info("=" * 80)

    # Generate training data
    training_data = generate_performance_training_data(n_samples=1500)

    # Initialize predictor
    predictor = YouthPerformancePyTorchPredictor()

    # Train model
    logger.info("Training performance model...")
    metrics = predictor.train(training_data, epochs=200, batch_size=32)

    logger.info(f"Training complete!")
    logger.info(f"  MAE: {metrics['mae']:.2f}")
    logger.info(f"  RMSE: {metrics['rmse']:.2f}")
    logger.info(f"  R²: {metrics['r2']:.3f}")
    logger.info(f"  Final Loss: {metrics['final_loss']:.4f}")

    # Save model
    model_dir = backend_dir / "app" / "ml" / "models"
    model_path = model_dir / PERFORMANCE_MODEL

    predictor.save_model(model_path)
    logger.info(f"Model saved to: {model_path}")

    # Test prediction
    logger.info("\nTesting model with sample prediction...")
    test_features = {
        'biological_age_factor': 1.0,
        'load_tolerance_ratio': 0.6,
        'skill_acquisition_rate': 0.8,
        'decision_making_velocity': 0.7,
        'pressure_performance_ratio': 0.75,
        'mental_fatigue_resistance': 0.65,
        'potential_gap_score': 0.7,
        'development_trajectory': 0.8
    }

    prediction = predictor.predict(test_features)
    logger.info(f"Sample prediction:")
    logger.info(f"  Performance 7d: {prediction['predictions']['performance_7d']:.1f}")
    logger.info(f"  Performance 30d: {prediction['predictions']['performance_30d']:.1f}")
    logger.info(f"  Growth potential: {prediction['predictions']['growth_potential']:.3f}")
    logger.info(f"  Injury risk: {prediction['predictions']['injury_risk']:.3f}")
    logger.info(f"  Confidence: {prediction['confidence']:.2f}")

    return metrics


def main():
    """Main training script."""
    logger.info("PyTorch Models Training Script")
    logger.info(f"PyTorch version: {torch.__version__}")
    logger.info(f"CUDA available: {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        logger.info(f"CUDA device: {torch.cuda.get_device_name(0)}")

    try:
        # Train readiness model
        readiness_metrics = train_readiness_model()

        # Train performance model
        performance_metrics = train_performance_model()

        # Summary
        logger.info("\n" + "=" * 80)
        logger.info("TRAINING SUMMARY")
        logger.info("=" * 80)
        logger.info("✅ Readiness Model:")
        logger.info(f"   MAE: {readiness_metrics['mae']:.2f}, R²: {readiness_metrics['r2']:.3f}")
        logger.info("✅ Performance Model:")
        logger.info(f"   MAE: {performance_metrics['mae']:.2f}, R²: {performance_metrics['r2']:.3f}")
        logger.info("\n🎉 All PyTorch models trained successfully!")
        logger.info("=" * 80)

    except Exception as e:
        logger.error(f"Training failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
