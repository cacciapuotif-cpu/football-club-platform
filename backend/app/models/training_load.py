"""Session rating of perceived exertion training load."""

from datetime import date as Date, datetime
from uuid import UUID, uuid4

from sqlalchemy import Boolean, CheckConstraint, Column, DateTime, Float, Index, Integer, String, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel


class TrainingLoad(SQLModel, table=True):
    """Daily/player sRPE load record used by the permanent feature store."""

    __tablename__ = "training_load"
    __table_args__ = (
        UniqueConstraint("player_id", "session_id", name="uq_training_load_player_session"),
        CheckConstraint("duration_min > 0", name="ck_training_load_duration_positive"),
        CheckConstraint("rpe BETWEEN 1 AND 10", name="ck_training_load_rpe_range"),
        CheckConstraint("srpe_load = duration_min * rpe", name="ck_training_load_srpe_calculated"),
        CheckConstraint("session_source <> ''", name="ck_training_load_session_source"),
        Index("ix_training_load_org_player_date", "org_id", "player_id", "date"),
        Index("ix_training_load_external_session_id", "external_session_id"),
        Index("ix_training_load_session_source", "session_source"),
        Index(
            "uq_training_load_player_date_external_session",
            "player_id",
            "date",
            "external_session_id",
            unique=True,
            postgresql_where=text("external_session_id IS NOT NULL"),
        ),
    )

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    org_id: UUID = Field(foreign_key="organizations.id", index=True)
    player_id: UUID = Field(foreign_key="players.id", index=True)
    session_id: UUID | None = Field(default=None, foreign_key="training_sessions.id", index=True)
    date: Date = Field(index=True)
    duration_min: int = Field(gt=0)
    rpe: int | None = Field(default=None, ge=1, le=10)
    srpe_load: float | None = Field(default=None, sa_column=Column(Float, nullable=True))
    total_distance_m: float | None = Field(default=None, ge=0)
    work_rate_m_min: float | None = Field(default=None, ge=0)
    hid_m: float | None = Field(default=None, ge=0)
    sprint_distance_m: float | None = Field(default=None, ge=0)
    sprint_count: int | None = Field(default=None, ge=0, sa_column=Column(Integer, nullable=True))
    top_speed_ms: float | None = Field(default=None, ge=0)
    intense_accel_count: int | None = Field(default=None, ge=0, sa_column=Column(Integer, nullable=True))
    high_accel_efforts: int | None = Field(default=None, ge=0, sa_column=Column(Integer, nullable=True))
    high_decel_efforts: int | None = Field(default=None, ge=0, sa_column=Column(Integer, nullable=True))
    session_source: str = Field(default="manual", max_length=20, sa_column=Column(String(20), nullable=False, server_default="manual"))
    external_session_id: str | None = Field(default=None, max_length=120, index=True)
    aggregated_from_phases: bool = Field(default=False, sa_column=Column(Boolean, nullable=False, server_default="false"))
    metrics_extra: dict | None = Field(default=None, sa_column=Column(JSONB, nullable=True))
    session_type: str = Field(max_length=50, sa_column=Column(String(50), nullable=False))
    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    )
    updated_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    )
