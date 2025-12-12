"""
Test PyTorch integration with existing API infrastructure.

This script verifies that:
1. ReadinessInferenceService uses PyTorch models
2. YouthPerformancePredictor uses PyTorch models
3. All predictions work correctly
"""

import logging
import sys
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_readiness_inference():
    """Test readiness inference service with PyTorch."""
    logger.info("=" * 80)
    logger.info("TESTING READINESS INFERENCE SERVICE (PyTorch)")
    logger.info("=" * 80)

    from app.ml.inference_service import ensure_model_ready

    service = ensure_model_ready()

    # Test prediction
    test_features = {
        "age_years": 22.0,
        "position_code": 2.0,
        "session_load": 650.0,
        "wellness_score": 75.0
    }

    logger.info(f"Test features: {test_features}")
    result = service.predict(test_features)

    logger.info(f"\nPrediction results:")
    logger.info(f"  Expected performance: {result.expected_performance:.2f}")
    logger.info(f"  Confidence interval: [{result.confidence_lower:.2f}, {result.confidence_upper:.2f}]")
    logger.info(f"  Overload probability: {result.overload_probability:.3f}")
    logger.info(f"  Overload risk level: {result.overload_risk_level}")
    logger.info(f"  Threshold: {result.threshold}")
    logger.info(f"  Model version: {result.model_version}")

    # Verify PyTorch is being used
    assert "pytorch" in result.model_version.lower(), "Model should be using PyTorch!"

    logger.info("\n✅ Readiness inference service working correctly with PyTorch!")
    return True


def test_performance_predictor():
    """Test youth performance predictor with PyTorch."""
    logger.info("\n" + "=" * 80)
    logger.info("TESTING YOUTH PERFORMANCE PREDICTOR (PyTorch)")
    logger.info("=" * 80)

    from app.ml.models.performance_predictor import YouthPerformancePredictor

    predictor = YouthPerformancePredictor()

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

    logger.info(f"Test features: {test_features}")
    result = predictor.predict(test_features)

    logger.info(f"\nPrediction results:")
    logger.info(f"  Performance 7d: {result['predictions']['performance_7d']:.1f}")
    logger.info(f"  Performance 30d: {result['predictions']['performance_30d']:.1f}")
    logger.info(f"  Growth potential: {result['predictions']['growth_potential']:.3f}")
    logger.info(f"  Injury risk: {result['predictions']['injury_risk']:.3f}")
    logger.info(f"  Confidence: {result['confidence']:.2f}")
    logger.info(f"  Model version: {result['model_version']}")

    logger.info(f"\nExplanations:")
    for key, values in result['explanations'].items():
        logger.info(f"  {key}: {values}")

    logger.info(f"\nRecommendations:")
    for i, rec in enumerate(result['recommendations'], 1):
        logger.info(f"  {i}. {rec}")

    # Verify PyTorch is being used
    assert "pytorch" in result['model_version'].lower(), "Model should be using PyTorch!"

    # Get model info
    model_info = predictor.get_model_info()
    logger.info(f"\nModel info:")
    logger.info(f"  Type: {model_info['model_type']}")
    logger.info(f"  Trained: {model_info['is_trained']}")
    logger.info(f"  Device: {model_info.get('device', 'N/A')}")

    logger.info("\n✅ Performance predictor working correctly with PyTorch!")
    return True


def test_batch_predictions():
    """Test batch predictions."""
    logger.info("\n" + "=" * 80)
    logger.info("TESTING BATCH PREDICTIONS")
    logger.info("=" * 80)

    from app.ml.inference_service import ensure_model_ready

    service = ensure_model_ready()

    # Create multiple feature maps
    feature_maps = [
        {"age_years": 20.0, "position_code": 0.0, "session_load": 500.0, "wellness_score": 80.0},
        {"age_years": 25.0, "position_code": 1.0, "session_load": 700.0, "wellness_score": 70.0},
        {"age_years": 30.0, "position_code": 2.0, "session_load": 600.0, "wellness_score": 65.0},
    ]

    results = service.predict_many(feature_maps)

    logger.info(f"Processed {len(results)} predictions:")
    for i, result in enumerate(results, 1):
        logger.info(f"  {i}. Performance: {result.expected_performance:.2f}, "
                   f"Risk: {result.overload_risk_level}, "
                   f"Threshold: {result.threshold}")

    logger.info("\n✅ Batch predictions working correctly!")
    return True


def main():
    """Run all integration tests."""
    logger.info("PyTorch Integration Test Suite")
    logger.info("=" * 80)

    try:
        # Test readiness inference
        test_readiness_inference()

        # Test performance predictor
        test_performance_predictor()

        # Test batch predictions
        test_batch_predictions()

        # Summary
        logger.info("\n" + "=" * 80)
        logger.info("TEST SUMMARY")
        logger.info("=" * 80)
        logger.info("✅ Readiness Inference Service: PASSED")
        logger.info("✅ Youth Performance Predictor: PASSED")
        logger.info("✅ Batch Predictions: PASSED")
        logger.info("\n🎉 All PyTorch integration tests passed!")
        logger.info("=" * 80)

    except Exception as e:
        logger.error(f"Test failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
