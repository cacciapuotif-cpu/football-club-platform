"""
SQLModel database models.
All models are imported here for Alembic auto-generation.
"""

from app.models.audit import AuditLog
from app.models.benchmark import BenchmarkData
from app.models.injury import Injury
from app.models.injury_event import InjuryEvent
from app.models.match import Attendance, Match
from app.models.ml import DriftMetrics, MLModelVersion, MLPrediction
from app.models.organization import Organization
from app.models.performance import (
    HealthMonitoring,
    PsychologicalProfile,
    TacticalCognitive,
    TechnicalStats,
)
from app.models.plan import PlanAdherence, PlanTask, TrainingPlan
from app.models.player import Player
from app.models.player_stats import PlayerStats
from app.models.player_training_stats import PlayerTrainingStats
from app.models.report import Report, ReportCache
from app.models.sensor import SensorData
from app.models.session import TrainingSession
from app.models.source_identity import PlayerSourceKey, SourceMetricDefinition
from app.models.team import Season, Team
from app.models.training_load import TrainingLoad
from app.models.test import PhysicalTest, TacticalTest, TechnicalTest
from app.models.wellness import WellnessData
from app.models.user import User
# Video models replaced by video_analysis.py
from app.models.video_analysis import VideoAsset, VideoEvent, VideoClip, TrackingData
from app.models.sessions_wellness import (
    Athlete,
    Session,
    SessionParticipation,
    WellnessReading,
    Feature,
    Prediction,
    Alert,
)
from app.models.advanced_tracking import (
    AutomatedInsight,
    DailyReadiness,
    MatchPlayerStats,
    PerformanceSnapshot,
    PlayerGoal,
)

# New EAV models for flexible metrics
from app.models.wellness_eav import WellnessSession, WellnessMetric
from app.models.training_eav import TrainingAttendance, TrainingMetric
from app.models.match_eav import MatchMetric, MatchPlayerPosition
from app.models.catalog import MetricCatalog, DataQualityLog, DataCompleteness

# Data Hub models
from app.models.import_jobs import DataImportJob

# Questionnaire models
from app.models.questionnaires import (
    Questionnaire,
    QuestionnaireItem,
    QuestionnaireLink,
    QuestionnaireResponse,
    QuestionnaireAnswer,
)

__all__ = [
    "User",
    "Organization",
    "Team",
    "Season",
    "Player",
    "PlayerStats",
    "PlayerTrainingStats",
    "Match",
    "Attendance",
    "TrainingSession",
    "TrainingLoad",
    "PlayerSourceKey",
    "SourceMetricDefinition",
    "PhysicalTest",
    "TechnicalTest",
    "TacticalTest",
    "WellnessData",
    "TechnicalStats",
    "TacticalCognitive",
    "PsychologicalProfile",
    "HealthMonitoring",
    "Injury",
    "InjuryEvent",
    "TrainingPlan",
    "PlanTask",
    "PlanAdherence",
    "VideoAsset",
    "VideoEvent",
    "VideoClip",
    "TrackingData",
    "SensorData",
    "MLPrediction",
    "MLModelVersion",
    "DriftMetrics",
    "Report",
    "ReportCache",
    "AuditLog",
    "BenchmarkData",
    # Advanced tracking models
    "PerformanceSnapshot",
    "PlayerGoal",
    "MatchPlayerStats",
    "DailyReadiness",
    "AutomatedInsight",
    # EAV models for flexible metrics
    "WellnessSession",
    "WellnessMetric",
    "TrainingAttendance",
    "TrainingMetric",
    "MatchMetric",
    "MatchPlayerPosition",
    "MetricCatalog",
    "DataQualityLog",
    "DataCompleteness",
    "Athlete",
    "Session",
    "SessionParticipation",
    "WellnessReading",
    "Feature",
    "Prediction",
    "Alert",
    # Data Hub models
    "DataImportJob",
    # Questionnaire models
    "Questionnaire",
    "QuestionnaireItem",
    "QuestionnaireLink",
    "QuestionnaireResponse",
    "QuestionnaireAnswer",
]
