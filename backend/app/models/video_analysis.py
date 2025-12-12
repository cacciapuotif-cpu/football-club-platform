"""Video Analysis models for tracking, heatmaps, events, and clips."""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4

from sqlmodel import Column, DateTime, Field, JSON, SQLModel, Text
from sqlalchemy import func


class VideoProcessingStatus(str, Enum):
    """Video processing status."""

    PENDING = "pending"
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"


class VideoEventType(str, Enum):
    """Video event types."""

    GOAL = "goal"
    SHOT = "shot"
    SAVE = "save"
    FOUL = "foul"
    YELLOW_CARD = "yellow_card"
    RED_CARD = "red_card"
    SUBSTITUTION = "substitution"
    CORNER = "corner"
    FREE_KICK = "free_kick"
    PENALTY = "penalty"
    OFFSIDE = "offside"
    INJURY = "injury"
    MANUAL = "manual"
    OTHER = "other"


class VideoAsset(SQLModel, table=True):
    """
    Video asset linked to a session.
    Manages upload, processing, and metadata.
    """

    __tablename__ = "video_assets"

    id: UUID = Field(default_factory=uuid4, primary_key=True)

    # Link to session
    session_id: UUID = Field(foreign_key="sessions.session_id", index=True)
    team_id: UUID | None = Field(default=None, foreign_key="teams.id", index=True)

    # Video metadata
    title: str = Field(max_length=255)
    description: str | None = Field(default=None, sa_column=Column(Text))
    duration_seconds: float | None = Field(default=None)
    fps: float | None = Field(default=None)  # frames per second
    resolution_width: int | None = Field(default=None)
    resolution_height: int | None = Field(default=None)

    # Storage
    file_path: str = Field(max_length=500, description="Storage path (S3, local, etc.)")
    file_size_bytes: int | None = Field(default=None)
    thumbnail_path: str | None = Field(default=None, max_length=500)

    # Processing
    processing_status: VideoProcessingStatus = Field(default=VideoProcessingStatus.PENDING)
    processing_started_at: datetime | None = Field(default=None)
    processing_completed_at: datetime | None = Field(default=None)
    processing_error: str | None = Field(default=None, sa_column=Column(Text))

    # Multi-tenancy
    tenant_id: UUID = Field(foreign_key="organizations.id", index=True)

    # Timestamps
    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), server_default=func.now())
    )
    updated_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    )

    class Config:
        use_enum_values = True


class TrackingData(SQLModel, table=True):
    """
    Player/team tracking data extracted from video.
    Stores position, velocity, and movement metrics.
    """

    __tablename__ = "tracking_data"

    id: UUID = Field(default_factory=uuid4, primary_key=True)

    # Link to video and player
    video_id: UUID = Field(foreign_key="video_assets.id", index=True)
    player_id: UUID | None = Field(default=None, foreign_key="players.id", index=True)
    team_id: UUID | None = Field(default=None, foreign_key="teams.id", index=True)

    # Time reference
    timestamp_seconds: float = Field(ge=0, description="Time in video (seconds)")
    half: int | None = Field(default=None, ge=1, le=2, description="1st or 2nd half")

    # Position data (normalized 0-1 or absolute meters)
    position_x: float | None = Field(default=None, description="X position on field")
    position_y: float | None = Field(default=None, description="Y position on field")

    # Movement metrics
    velocity_mps: float | None = Field(default=None, ge=0, description="Velocity in m/s")
    acceleration_mps2: float | None = Field(default=None, description="Acceleration in m/s²")
    distance_meters: float | None = Field(default=None, ge=0, description="Distance covered")

    # Additional metrics (can be extended)
    tracking_metadata: dict | None = Field(default=None, sa_column=Column(JSON), description="Additional tracking metadata")

    # Multi-tenancy
    tenant_id: UUID = Field(foreign_key="organizations.id", index=True)

    # Timestamps
    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), server_default=func.now())
    )

    class Config:
        use_enum_values = True


class VideoEvent(SQLModel, table=True):
    """
    Event marker in video (goal, shot, foul, etc.).
    Used for timeline and clip generation.
    """

    __tablename__ = "video_events"

    id: UUID = Field(default_factory=uuid4, primary_key=True)

    # Link to video
    video_id: UUID = Field(foreign_key="video_assets.id", index=True)
    session_id: UUID = Field(foreign_key="sessions.session_id", index=True)

    # Event details
    event_type: VideoEventType
    timestamp_seconds: float = Field(ge=0, description="Event time in video (seconds)")
    half: int | None = Field(default=None, ge=1, le=2)

    # Entities involved
    player_id: UUID | None = Field(default=None, foreign_key="players.id", index=True)
    team_id: UUID | None = Field(default=None, foreign_key="teams.id", index=True)

    # Description
    title: str = Field(max_length=255)
    description: str | None = Field(default=None, sa_column=Column(Text))

    # Manual or auto-detected
    is_manual: bool = Field(default=False, description="Manually added vs auto-detected")

    # Additional data
    event_metadata: dict | None = Field(default=None, sa_column=Column(JSON))

    # Multi-tenancy
    tenant_id: UUID = Field(foreign_key="organizations.id", index=True)

    # Timestamps
    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), server_default=func.now())
    )
    updated_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    )

    class Config:
        use_enum_values = True


class VideoClip(SQLModel, table=True):
    """
    Generated video clip from an event.
    Contains pre/post seconds and output path.
    """

    __tablename__ = "video_clips"

    id: UUID = Field(default_factory=uuid4, primary_key=True)

    # Link to video and event
    video_id: UUID = Field(foreign_key="video_assets.id", index=True)
    event_id: UUID | None = Field(default=None, foreign_key="video_events.id", index=True)

    # Clip parameters
    start_seconds: float = Field(ge=0)
    end_seconds: float = Field(ge=0)
    duration_seconds: float | None = Field(default=None, ge=0)

    # Output
    clip_path: str | None = Field(default=None, max_length=500, description="Generated clip file path")
    thumbnail_path: str | None = Field(default=None, max_length=500)

    # Processing
    processing_status: VideoProcessingStatus = Field(default=VideoProcessingStatus.PENDING)
    processing_error: str | None = Field(default=None, sa_column=Column(Text))

    # Metadata
    title: str | None = Field(default=None, max_length=255)
    description: str | None = Field(default=None, sa_column=Column(Text))
    tags: list[str] | None = Field(default=None, sa_column=Column(JSON))

    # Multi-tenancy
    tenant_id: UUID = Field(foreign_key="organizations.id", index=True)

    # Timestamps
    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), server_default=func.now())
    )
    updated_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    )

    class Config:
        use_enum_values = True
