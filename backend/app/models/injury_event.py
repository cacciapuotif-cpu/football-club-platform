"""ML-grade injury event source of truth."""

from datetime import date, datetime
from enum import Enum
from uuid import UUID, uuid4

from sqlalchemy import Boolean, CheckConstraint, Column, DateTime, Index, String, Text, func
from sqlmodel import Field, SQLModel


class InjuryEventType(str, Enum):
    MUSCLE = "muscle"
    JOINT = "joint"
    BONE = "bone"
    TENDON = "tendon"
    OTHER = "other"


class InjuryMechanism(str, Enum):
    CONTACT = "contact"
    NON_CONTACT = "non_contact"
    OVERUSE = "overuse"
    UNKNOWN = "unknown"


class InjuryEvent(SQLModel, table=True):
    """Time-loss injury event used for readiness labels and audit trail."""

    __tablename__ = "injury_events"
    __table_args__ = (
        CheckConstraint("date_return IS NULL OR date_return >= date_onset", name="ck_injury_events_return_after_onset"),
        CheckConstraint("severity_days_lost IS NULL OR severity_days_lost >= 0", name="ck_injury_events_severity_non_negative"),
        Index("ix_injury_events_org_player_onset", "org_id", "player_id", "date_onset"),
    )

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    org_id: UUID = Field(foreign_key="organizations.id", index=True)
    player_id: UUID = Field(foreign_key="players.id", index=True)
    date_onset: date = Field(index=True)
    date_return: date | None = None
    injury_type: InjuryEventType = Field(sa_column=Column(String(20), nullable=False))
    body_location: str = Field(max_length=120)
    severity_days_lost: int | None = Field(default=None, ge=0)
    mechanism: InjuryMechanism = Field(default=InjuryMechanism.UNKNOWN, sa_column=Column(String(20), nullable=False))
    is_recurrence: bool = Field(default=False, sa_column=Column(Boolean, nullable=False, server_default="false"))
    notes: str | None = Field(default=None, sa_column=Column(Text))
    created_by: UUID | None = Field(default=None, index=True)
    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    )
    updated_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    )

    class Config:
        use_enum_values = True
