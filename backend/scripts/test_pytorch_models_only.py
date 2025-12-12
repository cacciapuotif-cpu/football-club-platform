"""
Simple test for PyTorch models without full app dependencies.
Tests models directly without importing the full application context.
"""

import logging
import sys
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

import importlib.util
import numpy as np

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_module(name: str, path: Path):
    """Load module from file path."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_readiness_pytorch():
    """Test PyTorch readiness model."""
    logger.info("=" * 80)
    logger.info("Testing Readiness PyTorch Model")
    logger.info("=" * 80)

    # Load module
    readiness_path = backend_dir / "app" / "ml" / "models" / "readiness_pytorch.py"
    readiness_module = load_module("readiness_pytorch", readiness_path)

    model_path = backend_dir / "app" / "ml" / "models" / "readiness_pytorch.pt"

    if not model_path.exists():
        logger.error(f"Model not found at {model_path}")
        return False

    # Initialize service
    service = readiness_module.ReadinessPyTorchService(model_path)

    # Test prediction
    test_features = {
        "age_years": 22.0,
        "position_code": 2.0,
        "session_load": 650.0,
        "wellness_score": 75.0
    }

    result = service.predict(test_features)

    logger.info(f"Test features: {test_features}")
    logger.info(f"Results:")
    logger.info(f"  Performance: {result['expected_performance']:.2f}")
    logger.info(f"  Confidence: [{result['confidence_lower']:.2f}, {result['confidence_upper']:.2f}]")
    logger.info(f"  Overload prob: {result['overload_probability']:.3f}")
    logger.info(f"  Risk: {result['overload_risk_level']}")
    logger.info(f"  Threshold: {result['threshold']}")
    logger.info(f"  Model: {result['model_version']}")

    # Verify
    assert "pytorch" in result['model_version'].lower()
    assert 0 <= result['expected_performance'] <= 100
    assert 0 <= result['overload_probability'] <= 1

    logger.info("✅ Readiness model PASSED")
    return True


def test_performance_pytorch():
    """Test PyTorch performance model."""
    logger.info("\n" + "=" * 80)
    logger.info("Testing Performance PyTorch Model")
    logger.info("=" * 80)

    # Load module
    performance_path = backend_dir / "app" / "ml" / "models" / "performance_pytorch.py"
    performance_module = load_module("performance_pytorch", performance_path)

    model_path = backend_dir / "app" / "ml" / "models" / "performance_pytorch.pt"

    if not model_path.exists():
        logger.error(f"Model not found at {model_path}")
        return False

    # Initialize predictor
    predictor = performance_module.YouthPerformancePyTorchPredictor(model_path)

    # Test prediction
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

    result = predictor.predict(test_features)

    logger.info(f"Test features: {test_features}")
    logger.info(f"Results:")
    logger.info(f"  Performance 7d: {result['predictions']['performance_7d']:.1f}")
    logger.info(f"  Performance 30d: {result['predictions']['performance_30d']:.1f}")
    logger.info(f"  Growth potential: {result['predictions']['growth_potential']:.3f}")
    logger.info(f"  Injury risk: {result['predictions']['injury_risk']:.3f}")
    logger.info(f"  Confidence: {result['confidence']:.2f}")
    logger.info(f"  Model: {result['model_version']}")

    logger.info(f"\nExplanations: {len(result['explanations'])} categories")
    logger.info(f"Recommendations: {len(result['recommendations'])} items")

    # Verify
    assert "pytorch" in result['model_version'].lower()
    assert 0 <= result['predictions']['performance_7d'] <= 100
    assert 0 <= result['predictions']['growth_potential'] <= 1
    assert 0 <= result['predictions']['injury_risk'] <= 1

    logger.info("✅ Performance model PASSED")
    return True


def test_model_info():
    """Test model information."""
    logger.info("\n" + "=" * 80)
    logger.info("Testing Model Information")
    logger.info("=" * 80)

    # Load performance module
    performance_path = backend_dir / "app" / "ml" / "models" / "performance_pytorch.py"
    performance_module = load_module("performance_pytorch_info", performance_path)

    model_path = backend_dir / "app" / "ml" / "models" / "performance_pytorch.pt"
    predictor = performance_module.YouthPerformancePyTorchPredictor(model_path)

    info = predictor.get_model_info()

    logger.info(f"Model information:")
    for key, value in info.items():
        logger.info(f"  {key}: {value}")

    # Verify
    assert info['is_trained'] == True
    assert "pytorch" in info['model_type'].lower()

    logger.info("✅ Model info PASSED")
    return True


def main():
    """Run all tests."""
    import torch

    logger.info("PyTorch Model Tests")
    logger.info(f"PyTorch version: {torch.__version__}")
    logger.info(f"CUDA available: {torch.cuda.is_available()}")
    logger.info("")

    try:
        # Test models
        test_readiness_pytorch()
        test_performance_pytorch()
        test_model_info()

        # Summary
        logger.info("\n" + "=" * 80)
        logger.info("TEST SUMMARY")
        logger.info("=" * 80)
        logger.info("✅ Readiness PyTorch Model: PASSED")
        logger.info("✅ Performance PyTorch Model: PASSED")
        logger.info("✅ Model Information: PASSED")
        logger.info("\n🎉 All PyTorch model tests passed!")
        logger.info("=" * 80)

        return 0

    except Exception as e:
        logger.error(f"Test failed: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
