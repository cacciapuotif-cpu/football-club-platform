"""Session rating of perceived exertion training load."""

from datetime import date as Date, datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, Column, DateTime, Float, Index, String, UniqueConstraint, func
from sqlmodel import Field, SQLModel


class TrainingLoad(SQLModel, table=True):
    """Daily/player sRPE load record used by the permanent feature store."""

    __tablename__ = "training_load"
    __table_args__ = (
        UniqueConstraint("player_id", "session_id", name="uq_training_load_player_session"),
        CheckConstraint("duration_min > 0", name="ck_training_load_duration_positive"),
        CheckConstraint("rpe BETWEEN 1 AND 10", name="ck_training_load_rpe_range"),
        CheckConstraint("srpe_load = duration_min * rpe", name="ck_training_load_srpe_calculated"),
        Index("ix_training_load_org_player_date", "org_id", "player_id", "date"),
    )

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    org_id: UUID = Field(foreign_key="organizations.id", index=True)
    player_id: UUID = Field(foreign_key="players.id", index=True)
    session_id: UUID | None = Field(default=None, foreign_key="training_sessions.id", index=True)
    date: Date = Field(index=True)
    duration_min: int = Field(gt=0)
    rpe: int = Field(ge=1, le=10)
    srpe_load: float = Field(sa_column=Column(Float, nullable=False))
    session_type: str = Field(max_length=50, sa_column=Column(String(50), nullable=False))
    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    )
    updated_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    )
