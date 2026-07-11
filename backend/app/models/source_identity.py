"""Source identity and source metric definitions."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import Column, DateTime, Float, Index, String, UniqueConstraint, func
from sqlmodel import Field, SQLModel


class SourceMetricDefinition(SQLModel, table=True):
    """Versioned semantics for source-specific external load metrics."""

    __tablename__ = "source_metric_definitions"
    __table_args__ = (
        UniqueConstraint("source", "metric", name="uq_source_metric_definitions_source_metric"),
        Index("ix_source_metric_definitions_source", "source"),
    )

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    source: str = Field(max_length=50, sa_column=Column(String(50), nullable=False))
    metric: str = Field(max_length=80, sa_column=Column(String(80), nullable=False))
    threshold_value: float | None = Field(default=None, sa_column=Column(Float, nullable=True))
    threshold_unit: str | None = Field(default=None, max_length=40)
    note: str | None = Field(default=None, max_length=500)
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now(), nullable=False))


class PlayerSourceKey(SQLModel, table=True):
    """Stable mapping between canonical players and source-local identifiers."""

    __tablename__ = "player_source_keys"
    __table_args__ = (
        UniqueConstraint("org_id", "source", "source_key", name="uq_player_source_keys_org_source_key"),
        Index("ix_player_source_keys_org_player", "org_id", "player_id"),
        Index("ix_player_source_keys_source", "source"),
    )

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    org_id: UUID = Field(foreign_key="organizations.id", index=True)
    player_id: UUID = Field(foreign_key="players.id", index=True)
    source: str = Field(max_length=50, sa_column=Column(String(50), nullable=False))
    source_key: str = Field(max_length=255, sa_column=Column(String(255), nullable=False))
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now(), nullable=False))
