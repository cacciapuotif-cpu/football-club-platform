"""Import Jobs schemas for API request/response validation."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.import_jobs import ImportJobType, ImportJobStatus


class DataImportJobBase(BaseModel):
    """Base import job fields."""

    job_type: ImportJobType
    status: ImportJobStatus
    metadata_json: dict | None = None
    error_message: str | None = None
    rows_processed: int | None = None
    rows_failed: int | None = None
    rows_success: int | None = None


class DataImportJobCreate(BaseModel):
    """Schema for creating a new import job (internal use)."""

    job_type: ImportJobType
    organization_id: UUID
    metadata_json: dict | None = None


class DataImportJobResponse(BaseModel):
    """Schema for import job response."""

    id: UUID
    organization_id: UUID
    job_type: ImportJobType
    status: ImportJobStatus
    metadata_json: dict | None = None
    error_message: str | None = None
    rows_processed: int | None = None
    rows_failed: int | None = None
    rows_success: int | None = None
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None
    created_by_user_id: UUID | None = None

    class Config:
        from_attributes = True


class DataImportJobListResponse(BaseModel):
    """Schema for list of import jobs."""

    jobs: list[DataImportJobResponse]
    total: int
