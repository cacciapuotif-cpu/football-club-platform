"""
Machine Learning module for Football Club Platform.
PyTorch-based youth soccer player development prediction and analysis.
"""

# Lazy imports to avoid circular dependencies and missing optional dependencies
__all__ = [
    "YouthSoccerFeatureEngine",
    "YouthPerformancePredictor",
]


def __getattr__(name):
    """Lazy import to avoid circular dependencies."""
    if name == "YouthSoccerFeatureEngine":
        from app.ml.core.feature_engine import YouthSoccerFeatureEngine
        return YouthSoccerFeatureEngine
    elif name == "YouthPerformancePredictor":
        from app.ml.models.performance_predictor import YouthPerformancePredictor
        return YouthPerformancePredictor
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
