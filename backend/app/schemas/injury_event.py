"""Schemas for ML-grade injury event collection."""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

InjuryTypeLiteral = Literal["muscle", "joint", "bone", "tendon", "other"]
MechanismLiteral = Literal["contact", "non_contact", "overuse", "unknown"]


class InjuryEventBase(BaseModel):
    player_id: UUID
    date_onset: date
    date_return: date | None = None
    injury_type: InjuryTypeLiteral
    body_location: str = Field(..., min_length=1, max_length=120)
    mechanism: MechanismLiteral = "unknown"
    is_recurrence: bool = False
    notes: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def validate_dates(self) -> "InjuryEventBase":
        if self.date_return is not None and self.date_return < self.date_onset:
            raise ValueError("date_return must be greater than or equal to date_onset")
        return self


class InjuryEventCreate(InjuryEventBase):
    pass


class InjuryEventUpdate(BaseModel):
    date_onset: date | None = None
    date_return: date | None = None
    injury_type: InjuryTypeLiteral | None = None
    body_location: str | None = Field(default=None, min_length=1, max_length=120)
    mechanism: MechanismLiteral | None = None
    is_recurrence: bool | None = None
    notes: str | None = Field(default=None, max_length=2000)


class InjuryEventCloseRequest(BaseModel):
    date_return: date


class InjuryEventResponse(BaseModel):
    id: UUID
    org_id: UUID
    player_id: UUID
    date_onset: date
    date_return: date | None = None
    injury_type: str
    body_location: str
    severity_days_lost: int | None = None
    mechanism: str
    is_recurrence: bool
    notes: str | None = None
    created_by: UUID | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    class Config:
        from_attributes = True


class InjuryEventListResponse(BaseModel):
    items: list[InjuryEventResponse]
    total: int
    page: int
    page_size: int
