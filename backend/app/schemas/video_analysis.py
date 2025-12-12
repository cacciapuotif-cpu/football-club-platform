"""Pydantic schemas for Video Analysis API."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.video_analysis import VideoEventType, VideoProcessingStatus


# ============================================
# VIDEO ASSET SCHEMAS
# ============================================


class VideoAssetCreate(BaseModel):
    """Schema for creating a new video asset."""

    session_id: UUID
    team_id: UUID | None = None
    title: str = Field(max_length=255)
    description: str | None = None
    file_path: str = Field(max_length=500)


class VideoAssetResponse(BaseModel):
    """Schema for video asset response."""

    id: UUID
    session_id: UUID
    team_id: UUID | None
    title: str
    description: str | None
    duration_seconds: float | None
    fps: float | None
    resolution_width: int | None
    resolution_height: int | None
    file_path: str
    file_size_bytes: int | None
    thumbnail_path: str | None
    processing_status: VideoProcessingStatus
    processing_started_at: datetime | None
    processing_completed_at: datetime | None
    processing_error: str | None
    created_at: datetime
    updated_at: datetime


class VideoAssetListItem(BaseModel):
    """Schema for video asset in list view."""

    id: UUID
    session_id: UUID
    team_id: UUID | None
    title: str
    duration_seconds: float | None
    thumbnail_path: str | None
    processing_status: VideoProcessingStatus
    created_at: datetime


class VideoAssetsPage(BaseModel):
    """Paginated video assets response."""

    items: list[VideoAssetListItem]
    page: int
    page_size: int
    total: int
    has_next: bool


# ============================================
# TRACKING DATA SCHEMAS
# ============================================


class TrackingDataPoint(BaseModel):
    """Single tracking data point."""

    id: UUID
    video_id: UUID
    player_id: UUID | None
    team_id: UUID | None
    timestamp_seconds: float
    half: int | None
    position_x: float | None
    position_y: float | None
    velocity_mps: float | None
    acceleration_mps2: float | None
    distance_meters: float | None
    metadata: dict | None


class TrackingDataResponse(BaseModel):
    """Response with tracking data for a video."""

    video_id: UUID
    player_id: UUID | None
    team_id: UUID | None
    data_points: list[TrackingDataPoint]


class HeatmapData(BaseModel):
    """Heatmap aggregated data."""

    video_id: UUID
    player_id: UUID | None
    team_id: UUID | None
    grid_size: int = Field(default=20, description="Grid resolution (e.g., 20x20)")
    heatmap_values: list[list[float]] = Field(description="2D array of heatmap intensities")
    total_distance_meters: float | None
    avg_velocity_mps: float | None
    max_velocity_mps: float | None


# ============================================
# VIDEO EVENT SCHEMAS
# ============================================


class VideoEventCreate(BaseModel):
    """Schema for creating a video event."""

    video_id: UUID
    session_id: UUID
    event_type: VideoEventType
    timestamp_seconds: float = Field(ge=0)
    half: int | None = Field(default=None, ge=1, le=2)
    player_id: UUID | None = None
    team_id: UUID | None = None
    title: str = Field(max_length=255)
    description: str | None = None
    is_manual: bool = True
    metadata: dict | None = None


class VideoEventResponse(BaseModel):
    """Schema for video event response."""

    id: UUID
    video_id: UUID
    session_id: UUID
    event_type: VideoEventType
    timestamp_seconds: float
    half: int | None
    player_id: UUID | None
    team_id: UUID | None
    title: str
    description: str | None
    is_manual: bool
    metadata: dict | None
    created_at: datetime
    updated_at: datetime


class VideoEventListItem(BaseModel):
    """Schema for video event in list view."""

    id: UUID
    event_type: VideoEventType
    timestamp_seconds: float
    half: int | None
    title: str
    player_id: UUID | None
    team_id: UUID | None
    created_at: datetime


class VideoEventsResponse(BaseModel):
    """Response with list of video events."""

    video_id: UUID
    events: list[VideoEventListItem]


# ============================================
# VIDEO CLIP SCHEMAS
# ============================================


class VideoClipCreate(BaseModel):
    """Schema for creating a video clip."""

    video_id: UUID
    event_id: UUID | None = None
    event_ids: list[UUID] | None = Field(default=None, description="Multiple events for batch clip generation")
    pre_seconds: float = Field(default=5.0, ge=0, description="Seconds before event")
    post_seconds: float = Field(default=5.0, ge=0, description="Seconds after event")
    title: str | None = None
    description: str | None = None
    tags: list[str] | None = None


class VideoClipResponse(BaseModel):
    """Schema for video clip response."""

    id: UUID
    video_id: UUID
    event_id: UUID | None
    start_seconds: float
    end_seconds: float
    duration_seconds: float | None
    clip_path: str | None
    thumbnail_path: str | None
    processing_status: VideoProcessingStatus
    processing_error: str | None
    title: str | None
    description: str | None
    tags: list[str] | None
    created_at: datetime
    updated_at: datetime


class VideoClipListItem(BaseModel):
    """Schema for video clip in list view."""

    id: UUID
    video_id: UUID
    event_id: UUID | None
    start_seconds: float
    end_seconds: float
    duration_seconds: float | None
    thumbnail_path: str | None
    processing_status: VideoProcessingStatus
    title: str | None
    created_at: datetime


class VideoClipsResponse(BaseModel):
    """Response with list of video clips."""

    video_id: UUID | None = None
    player_id: UUID | None = None
    clips: list[VideoClipListItem]
