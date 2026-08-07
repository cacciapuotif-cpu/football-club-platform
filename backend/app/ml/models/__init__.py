"""ML prediction models module."""

__all__ = ["YouthPerformancePredictor"]


def __getattr__(name: str):
    if name == "YouthPerformancePredictor":
        from app.ml.models.performance_predictor import YouthPerformancePredictor

        return YouthPerformancePredictor
    raise AttributeError(name)
