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
    rpe: int
    srpe_load: float
    session_type: str
    created_at: datetime | None = None
    updated_at: datetime | None = None

    class Config:
        from_attributes = True
