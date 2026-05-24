"""Data Import Job model for CSV ingestion and external data sources."""

from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Optional
from uuid import UUID, uuid4

from sqlmodel import Column, DateTime, Field, SQLModel, Text, JSON
from sqlalchemy import func


class ImportJobType(str, Enum):
    """Type of import job."""

    CSV_PLAYERS = "csv_players"
    CSV_SESSIONS = "csv_sessions"
    CSV_WELLNESS = "csv_wellness"
    CSV_TRAINING_METRICS = "csv_training_metrics"
    CSV_MATCH_METRICS = "csv_match_metrics"
    SENSOR_SYNC = "sensor_sync"
    FORM_RESPONSES = "form_responses"
    API_INTEGRATION = "api_integration"
    PLAYERMAKER_XLSX = "playermaker_xlsx"


class ImportJobStatus(str, Enum):
    """Status of import job."""

    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


class DataImportJob(SQLModel, table=True):
    """
    Data Import Job model.

    Tracks CSV uploads, sensor synchronization, form responses,
    and other data ingestion operations.

    Used by Data Hub for:
    - CSV import (players, sessions, wellness, metrics)
    - Automated sensor data sync
    - Questionnaire form responses ingestion
    - Third-party API integrations
    """

    __tablename__ = "data_import_jobs"

    id: UUID = Field(default_factory=uuid4, primary_key=True)

    # Multi-tenancy
    organization_id: UUID = Field(foreign_key="organizations.id", index=True)

    # Job configuration
    job_type: ImportJobType = Field(index=True)
    status: ImportJobStatus = Field(default=ImportJobStatus.PENDING, index=True)

    # Metadata (flexible JSON storage)
    # Examples:
    # - {"file_url": "s3://...", "filename": "players.csv", "rows_count": 150}
    # - {"sensor_type": "gps", "sync_from": "2025-11-01", "sync_to": "2025-11-16"}
    # - {"questionnaire_id": "uuid", "responses_count": 23}
    metadata_json: dict | None = Field(default=None, sa_column=Column(JSON))

    # Error tracking
    error_message: str | None = Field(default=None, max_length=1000)

    # Processing stats
    rows_processed: int | None = Field(default=None)
    rows_failed: int | None = Field(default=None)
    rows_success: int | None = Field(default=None)

    # Timestamps
    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), server_default=func.now())
    )
    started_at: datetime | None = Field(default=None)
    finished_at: datetime | None = Field(default=None)

    # Optional: user who created the job
    created_by_user_id: UUID | None = Field(default=None)

    class Config:
        use_enum_values = True
