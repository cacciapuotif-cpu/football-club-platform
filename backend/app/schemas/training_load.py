"""Schemas for post-session sRPE training load collection."""

from datetime import date as Date, datetime
from uuid import UUID

from pydantic import BaseModel, Field


class TrainingLoadCreate(BaseModel):
    player_id: UUID
    session_id: UUID | None = None
    date: Date
    duration_min: int = Field(..., gt=0)
    rpe: int = Field(..., ge=1, le=10)
    session_type: str = Field(..., min_length=1, max_length=50)


class TrainingLoadResponse(BaseModel):
    id: UUID
    org_id: UUID
    player_id: UUID
    session_id: UUID | None = None
    date: Date
    duration_min: int
    rpe: int | None = None
    srpe_load: float | None = None
    session_type: str
    total_distance_m: float | None = None
    work_rate_m_min: float | None = None
    hid_m: float | None = None
    sprint_distance_m: float | None = None
    sprint_count: int | None = None
    top_speed_ms: float | None = None
    intense_accel_count: int | None = None
    high_accel_efforts: int | None = None
    high_decel_efforts: int | None = None
    session_source: str = "manual"
    external_session_id: str | None = None
    aggregated_from_phases: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None

    class Config:
        from_attributes = True
