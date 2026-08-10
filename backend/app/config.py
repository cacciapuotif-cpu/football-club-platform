"""
Application configuration using Pydantic Settings.
Loads from environment variables and .env file.
"""

import json
from functools import lru_cache
from typing import Literal

from pydantic import AliasChoices, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # App
    APP_ENV: str = "production"
    APP_NAME: str = "Football Club Platform"
    API_VERSION: str = "v1"
    DEBUG: bool = False

    # Security
    JWT_SECRET: str = Field(..., min_length=32)
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRES_MIN: int = 30
    JWT_REFRESH_EXPIRES_DAYS: int = 7
    BCRYPT_ROUNDS: int = 12

    # CORS Configuration
    # IMPORTANT: Port 3001 is RESERVED for pythonpro - DO NOT USE
    # Frontend should use port 3000 (FCP_WEB_PORT=3000)
    SKIP_AUTH: bool = False

    @model_validator(mode="after")
    def _forbid_auth_bypass_in_production(self) -> "Settings":
        # Auth bypass grants admin to any request: never allowed outside dev.
        if self.SKIP_AUTH and self.APP_ENV == "production":
            raise ValueError(
                "SKIP_AUTH=true is not allowed with APP_ENV=production. "
                "Set SKIP_AUTH=false or run with APP_ENV=development."
            )
        return self

    CORS_ORIGINS: list[str] = Field(
        default=[
            "http://localhost:3000",
            "http://192.168.2.161:3000",
            "http://100.72.175.102:3000",
        ],
        validation_alias=AliasChoices("CORS_ORIGINS", "ALLOWED_ORIGINS"),
    )
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_MAX_AGE: int = 3600

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_origins(cls, value: str | list[str]) -> list[str]:
        """Parse comma-separated list of allowed origins for CORS."""
        if isinstance(value, list):
            origins = [origin.strip() for origin in value if origin]
        elif isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith("["):
                try:
                    parsed = json.loads(stripped)
                    if isinstance(parsed, list):
                        origins = [str(item).strip() for item in parsed if str(item).strip()]
                    else:
                        origins = []
                except (json.JSONDecodeError, TypeError):
                    origins = [origin.strip() for origin in stripped.split(",") if origin.strip()]
            else:
                origins = [origin.strip() for origin in stripped.split(",") if origin.strip()]
        else:
            raise TypeError("CORS_ORIGINS must be str or list[str]")

        if "*" in origins:
            raise ValueError("CORS_ORIGINS must list explicit origins; wildcard is not allowed")
        return origins

    # Database
    DATABASE_URL: str
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 10
    DB_ECHO: bool = False

    # Redis
    REDIS_URL: str = "redis://redis:6379/0"
    REDIS_MAX_CONNECTIONS: int = 50
    QUEUE_BACKEND: Literal["rq", "celery"] = "rq"

    # OIDC / JWT
    OIDC_ISSUER: str | None = None
    OIDC_AUDIENCE: str | None = None
    OIDC_JWKS_URL: str | None = None
    OIDC_JWKS_CACHE_SECONDS: int = 300
    OIDC_HTTP_TIMEOUT: float = 5.0
    OIDC_ROLE_CLAIM: str = "roles"
    OIDC_TENANT_CLAIM: str = "org_id"
    OIDC_USER_ID_CLAIM: str = "sub"
    OIDC_EMAIL_CLAIM: str = "email"

    # Storage
    STORAGE_BACKEND: Literal["local", "s3"] = "local"
    STORAGE_LOCAL_PATH: str = "/data/storage"
    UPLOAD_MAX_SIZE_MB: int = 500

    # S3/MinIO
    S3_ENDPOINT_URL: str | None = None
    S3_BUCKET: str = "football-media"
    S3_ACCESS_KEY: str | None = None
    S3_SECRET_KEY: str | None = None
    S3_REGION: str = "eu-south-1"
    S3_USE_SSL: bool = False

    # Video Processing
    ENABLE_GPU: bool = False
    POSE_BACKEND: Literal["mediapipe", "yolo_pose"] = "mediapipe"
    VIDEO_KEYFRAME_SEC: int = 2
    VIDEO_PROCESS_TIMEOUT_SEC: int = 1800
    FFMPEG_THREADS: int = 4
    HEATMAP_FIELD_LENGTH_M: int = 105
    HEATMAP_FIELD_WIDTH_M: int = 68

    # Machine Learning
    USE_NEW_MODEL: bool = False
    ENABLE_LEGACY_ML_DEMO_ROUTES: bool = False
    ML_MODEL_VERSION: str = "1.0.0"
    ML_RETRAIN_MIN_SAMPLES: int = 100
    ML_DRIFT_PSI_WARN: float = 0.1
    ML_DRIFT_PSI_ALERT: float = 0.25
    ML_DRIFT_MAE_DEGRADE_THRESHOLD: float = 0.2
    ML_CALIBRATION_METHOD: Literal["isotonic", "platt"] = "isotonic"
    ML_SHAP_TIMEOUT_SEC: int = 30

    # Performance Thresholds
    PERF_THRESHOLD_LOW: float = 45.0
    PERF_THRESHOLD_HIGH: float = 70.0

    # Reports & PDF
    PDF_BACKEND: Literal["weasyprint", "reportlab"] = "weasyprint"
    PDF_LOCALE: str = "it-IT"
    PDF_TIMEZONE: str = "Europe/Rome"
    PDF_FOOTER_TEXT: str = "Generated by Football Club Platform"
    PDF_CACHE_HOURS: int = 24
    PDF_DPI: int = 150
    MATPLOTLIB_STYLE: str = "seaborn-v0_8-darkgrid"

    # SMTP (Optional)
    SMTP_ENABLED: bool = False
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str | None = None
    SMTP_PASSWORD: str | None = None
    SMTP_TLS: bool = True
    SMTP_FROM_NAME: str = "Football Club Platform"
    SMTP_FROM_EMAIL: str = "noreply@example.com"

    # VAPID Keys for Web Push (Required for browser notifications)
    VAPID_PUBLIC_KEY: str | None = None
    VAPID_PRIVATE_KEY: str | None = None

    # Frontend URL for notifications
    FRONTEND_URL: str = "http://localhost:3000"

    # Pseudonymous questionnaire/scoring service (server-to-server only)
    QUESTIONNAIRE_SERVICE_URL: str | None = None
    QUESTIONNAIRE_BFF_READ_API_KEY: SecretStr | None = None
    QUESTIONNAIRE_PROVISIONING_API_KEY: SecretStr | None = None
    QUESTIONNAIRE_SERVICE_TIMEOUT_SEC: float = Field(default=5.0, gt=0, le=30)

    # Cron / Scheduled Jobs
    CRON_WEEKLY_STAFF_BRIEF: str = "0 8 * * 1"
    MODEL_RETRAIN_CRON: str = "0 3 * * 1"
    DRIFT_CHECK_CRON: str = "0 4 * * *"
    CACHE_CLEANUP_CRON: str = "0 2 * * *"

    # GDPR & Privacy
    DATA_RETENTION_DAYS: int = 1095  # 3 years
    ANONYMIZE_EXPORTS: bool = True
    AUDIT_LOG_RETENTION_DAYS: int = 2555  # 7 years
    CONSENT_REQUIRED: bool = True
    MINOR_AGE_THRESHOLD: int = 18

    # Security
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_BURST: int = 100
    SESSION_COOKIE_SECURE: bool = True
    SESSION_COOKIE_HTTPONLY: bool = True
    SESSION_COOKIE_SAMESITE: str = "lax"

    # Observability
    ENABLE_METRICS: bool = True
    METRICS_PORT: int = 9090
    SENTRY_DSN: str | None = None
    SENTRY_ENVIRONMENT: str = "production"
    SENTRY_TRACES_SAMPLE_RATE: float = 0.1
    LOG_LEVEL: str = "INFO"
    WORKERS: int = 4

    # OpenTelemetry
    OTEL_ENABLED: bool = True
    OTEL_EXPORTER_OTLP_ENDPOINT: str = "http://otel-collector:4317"
    OTEL_SERVICE_NAME: str = "football-club-platform-api"
    OTEL_TRACES_EXPORTER: Literal["otlp", "console", "none"] = "otlp"
    OTEL_METRICS_EXPORTER: Literal["otlp", "console", "none"] = "otlp"

    # MLflow
    MLFLOW_TRACKING_URI: str = "http://mlflow:5000"
    MLFLOW_EXPERIMENT_NAME: str = "football-club-platform-injury-prediction"
    MLFLOW_REGISTRY_URI: str | None = None

    # Benchmark
    BENCHMARK_ENABLED: bool = True
    BENCHMARK_OPT_IN_DEFAULT: bool = False
    BENCHMARK_MIN_SAMPLES: int = 10
    BENCHMARK_CACHE_DAYS: int = 7

    # Multi-Tenancy
    TENANT_ISOLATION_STRICT: bool = True
    DEFAULT_TENANT_QUOTA_PLAYERS: int = 50
    DEFAULT_TENANT_QUOTA_STORAGE_GB: int = 10


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()  # type: ignore


# Global settings instance
settings = get_settings()
