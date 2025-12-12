"""Video Analysis API - videos, tracking, heatmaps, events, clips."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.dependencies import get_current_user
from app.models.user import User
from app.models.video_analysis import TrackingData, VideoAsset, VideoClip, VideoEvent
from app.schemas.video_analysis import (
    HeatmapData,
    TrackingDataPoint,
    TrackingDataResponse,
    VideoAssetCreate,
    VideoAssetListItem,
    VideoAssetResponse,
    VideoAssetsPage,
    VideoClipCreate,
    VideoClipListItem,
    VideoClipResponse,
    VideoClipsResponse,
    VideoEventCreate,
    VideoEventListItem,
    VideoEventResponse,
    VideoEventsResponse,
)

router = APIRouter()


# ============================================
# VIDEO ASSETS ENDPOINTS
# ============================================


@router.post(
    "/videos",
    response_model=VideoAssetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create video asset",
    description="Register a new video asset linked to a session.",
)
async def create_video_asset(
    payload: VideoAssetCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> VideoAssetResponse:
    """Create a new video asset."""
    video = VideoAsset(
        **payload.model_dump(),
        tenant_id=current_user.organization_id,
    )
    db.add(video)
    await db.commit()
    await db.refresh(video)
    return VideoAssetResponse.model_validate(video)


@router.get(
    "/videos",
    response_model=VideoAssetsPage,
    summary="List video assets",
    description="Return paginated video assets filtered by session or team.",
)
async def list_video_assets(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
    session_id: UUID | None = Query(None, alias="sessionId"),
    team_id: UUID | None = Query(None, alias="teamId"),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, alias="pageSize", ge=1, le=200),
) -> VideoAssetsPage:
    """List video assets with pagination."""
    filters = [VideoAsset.tenant_id == current_user.organization_id]

    if session_id:
        filters.append(VideoAsset.session_id == session_id)
    if team_id:
        filters.append(VideoAsset.team_id == team_id)

    count_stmt = select(func.count()).select_from(VideoAsset).where(*filters)
    total = (await db.execute(count_stmt)).scalar_one()

    offset = (page - 1) * page_size

    data_stmt = (
        select(VideoAsset)
        .where(*filters)
        .order_by(VideoAsset.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    result = await db.execute(data_stmt)
    videos = result.scalars().all()

    items = [VideoAssetListItem.model_validate(obj) for obj in videos]
    has_next = offset + len(items) < total

    return VideoAssetsPage(
        items=items,
        page=page,
        page_size=page_size,
        total=total,
        has_next=has_next,
    )


@router.get(
    "/videos/{video_id}",
    response_model=VideoAssetResponse,
    summary="Get video asset detail",
    description="Retrieve video asset metadata and processing status.",
)
async def get_video_asset(
    video_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> VideoAssetResponse:
    """Get video asset by ID."""
    stmt = select(VideoAsset).where(
        VideoAsset.id == video_id,
        VideoAsset.tenant_id == current_user.organization_id,
    )
    result = await db.execute(stmt)
    video = result.scalar_one_or_none()
    if not video:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")
    return VideoAssetResponse.model_validate(video)


# ============================================
# TRACKING DATA ENDPOINTS
# ============================================


@router.get(
    "/videos/{video_id}/tracking",
    response_model=TrackingDataResponse,
    summary="Get video tracking data",
    description="Retrieve tracking data for a video, optionally filtered by player or team.",
)
async def get_video_tracking(
    video_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
    player_id: UUID | None = Query(None, alias="playerId"),
    team_id: UUID | None = Query(None, alias="teamId"),
    half: int | None = Query(None, ge=1, le=2),
) -> TrackingDataResponse:
    """Get tracking data for a video."""
    # Verify video exists and belongs to tenant
    video_stmt = select(VideoAsset).where(
        VideoAsset.id == video_id,
        VideoAsset.tenant_id == current_user.organization_id,
    )
    video = (await db.execute(video_stmt)).scalar_one_or_none()
    if not video:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")

    # Fetch tracking data
    filters = [
        TrackingData.video_id == video_id,
        TrackingData.tenant_id == current_user.organization_id,
    ]

    if player_id:
        filters.append(TrackingData.player_id == player_id)
    if team_id:
        filters.append(TrackingData.team_id == team_id)
    if half:
        filters.append(TrackingData.half == half)

    stmt = select(TrackingData).where(*filters).order_by(TrackingData.timestamp_seconds.asc())
    result = await db.execute(stmt)
    tracking_rows = result.scalars().all()

    data_points = [TrackingDataPoint.model_validate(row) for row in tracking_rows]

    return TrackingDataResponse(
        video_id=video_id,
        player_id=player_id,
        team_id=team_id,
        data_points=data_points,
    )


@router.get(
    "/videos/{video_id}/heatmap",
    response_model=HeatmapData,
    summary="Get video heatmap",
    description="Generate aggregated heatmap data for a video, player, or team.",
)
async def get_video_heatmap(
    video_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
    player_id: UUID | None = Query(None, alias="playerId"),
    team_id: UUID | None = Query(None, alias="teamId"),
    grid_size: int = Query(20, ge=5, le=50, description="Heatmap grid resolution"),
) -> HeatmapData:
    """Generate heatmap from tracking data."""
    # Verify video exists
    video_stmt = select(VideoAsset).where(
        VideoAsset.id == video_id,
        VideoAsset.tenant_id == current_user.organization_id,
    )
    video = (await db.execute(video_stmt)).scalar_one_or_none()
    if not video:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")

    # Fetch tracking data
    filters = [
        TrackingData.video_id == video_id,
        TrackingData.tenant_id == current_user.organization_id,
    ]

    if player_id:
        filters.append(TrackingData.player_id == player_id)
    if team_id:
        filters.append(TrackingData.team_id == team_id)

    stmt = select(TrackingData).where(*filters)
    result = await db.execute(stmt)
    tracking_rows = result.scalars().all()

    # Build heatmap grid
    heatmap_grid = [[0.0 for _ in range(grid_size)] for _ in range(grid_size)]

    total_distance = 0.0
    velocities = []

    for row in tracking_rows:
        if row.position_x is not None and row.position_y is not None:
            # Normalize positions to grid (assuming positions are 0-1 normalized)
            grid_x = int(row.position_x * grid_size)
            grid_y = int(row.position_y * grid_size)

            if 0 <= grid_x < grid_size and 0 <= grid_y < grid_size:
                heatmap_grid[grid_y][grid_x] += 1.0

        if row.distance_meters:
            total_distance += row.distance_meters
        if row.velocity_mps is not None:
            velocities.append(row.velocity_mps)

    avg_velocity = sum(velocities) / len(velocities) if velocities else None
    max_velocity = max(velocities) if velocities else None

    return HeatmapData(
        video_id=video_id,
        player_id=player_id,
        team_id=team_id,
        grid_size=grid_size,
        heatmap_values=heatmap_grid,
        total_distance_meters=total_distance if total_distance > 0 else None,
        avg_velocity_mps=avg_velocity,
        max_velocity_mps=max_velocity,
    )


# ============================================
# VIDEO EVENTS ENDPOINTS
# ============================================


@router.post(
    "/videos/{video_id}/events",
    response_model=VideoEventResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create video event",
    description="Add a new event marker to a video (goal, shot, etc.).",
)
async def create_video_event(
    video_id: UUID,
    payload: VideoEventCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> VideoEventResponse:
    """Create a new video event."""
    # Verify video exists
    video_stmt = select(VideoAsset).where(
        VideoAsset.id == video_id,
        VideoAsset.tenant_id == current_user.organization_id,
    )
    video = (await db.execute(video_stmt)).scalar_one_or_none()
    if not video:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")

    # Create event
    event = VideoEvent(
        **payload.model_dump(),
        tenant_id=current_user.organization_id,
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return VideoEventResponse.model_validate(event)


@router.get(
    "/videos/{video_id}/events",
    response_model=VideoEventsResponse,
    summary="List video events",
    description="Retrieve all events for a video.",
)
async def list_video_events(
    video_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> VideoEventsResponse:
    """List all events for a video."""
    # Verify video exists
    video_stmt = select(VideoAsset).where(
        VideoAsset.id == video_id,
        VideoAsset.tenant_id == current_user.organization_id,
    )
    video = (await db.execute(video_stmt)).scalar_one_or_none()
    if not video:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")

    # Fetch events
    stmt = (
        select(VideoEvent)
        .where(
            VideoEvent.video_id == video_id,
            VideoEvent.tenant_id == current_user.organization_id,
        )
        .order_by(VideoEvent.timestamp_seconds.asc())
    )
    result = await db.execute(stmt)
    events = result.scalars().all()

    event_items = [VideoEventListItem.model_validate(event) for event in events]

    return VideoEventsResponse(video_id=video_id, events=event_items)


# ============================================
# VIDEO CLIPS ENDPOINTS
# ============================================


@router.post(
    "/videos/{video_id}/clips",
    response_model=VideoClipResponse | list[VideoClipResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Generate video clip",
    description="Generate clip(s) from event(s) with pre/post seconds.",
)
async def create_video_clip(
    video_id: UUID,
    payload: VideoClipCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> VideoClipResponse | list[VideoClipResponse]:
    """Generate video clip(s)."""
    # Verify video exists
    video_stmt = select(VideoAsset).where(
        VideoAsset.id == video_id,
        VideoAsset.tenant_id == current_user.organization_id,
    )
    video = (await db.execute(video_stmt)).scalar_one_or_none()
    if not video:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")

    clips_to_create = []

    # Batch clip generation for multiple events
    if payload.event_ids:
        for event_id in payload.event_ids:
            # Fetch event
            event_stmt = select(VideoEvent).where(
                VideoEvent.id == event_id,
                VideoEvent.video_id == video_id,
                VideoEvent.tenant_id == current_user.organization_id,
            )
            event = (await db.execute(event_stmt)).scalar_one_or_none()
            if not event:
                continue  # Skip invalid events

            start_seconds = max(0, event.timestamp_seconds - payload.pre_seconds)
            end_seconds = event.timestamp_seconds + payload.post_seconds
            duration = end_seconds - start_seconds

            clip = VideoClip(
                video_id=video_id,
                event_id=event_id,
                start_seconds=start_seconds,
                end_seconds=end_seconds,
                duration_seconds=duration,
                title=payload.title or f"Clip: {event.title}",
                description=payload.description,
                tags=payload.tags,
                tenant_id=current_user.organization_id,
            )
            clips_to_create.append(clip)

    # Single clip generation from one event
    elif payload.event_id:
        event_stmt = select(VideoEvent).where(
            VideoEvent.id == payload.event_id,
            VideoEvent.video_id == video_id,
            VideoEvent.tenant_id == current_user.organization_id,
        )
        event = (await db.execute(event_stmt)).scalar_one_or_none()
        if not event:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")

        start_seconds = max(0, event.timestamp_seconds - payload.pre_seconds)
        end_seconds = event.timestamp_seconds + payload.post_seconds
        duration = end_seconds - start_seconds

        clip = VideoClip(
            video_id=video_id,
            event_id=payload.event_id,
            start_seconds=start_seconds,
            end_seconds=end_seconds,
            duration_seconds=duration,
            title=payload.title or f"Clip: {event.title}",
            description=payload.description,
            tags=payload.tags,
            tenant_id=current_user.organization_id,
        )
        clips_to_create.append(clip)

    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either event_id or event_ids must be provided",
        )

    # Save all clips
    for clip in clips_to_create:
        db.add(clip)

    await db.commit()

    # Refresh all clips
    for clip in clips_to_create:
        await db.refresh(clip)

    # Return single or multiple
    if len(clips_to_create) == 1:
        return VideoClipResponse.model_validate(clips_to_create[0])
    else:
        return [VideoClipResponse.model_validate(clip) for clip in clips_to_create]


@router.get(
    "/videos/{video_id}/clips",
    response_model=VideoClipsResponse,
    summary="List video clips",
    description="Retrieve all clips for a video.",
)
async def list_video_clips(
    video_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> VideoClipsResponse:
    """List all clips for a video."""
    # Verify video exists
    video_stmt = select(VideoAsset).where(
        VideoAsset.id == video_id,
        VideoAsset.tenant_id == current_user.organization_id,
    )
    video = (await db.execute(video_stmt)).scalar_one_or_none()
    if not video:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")

    # Fetch clips
    stmt = (
        select(VideoClip)
        .where(
            VideoClip.video_id == video_id,
            VideoClip.tenant_id == current_user.organization_id,
        )
        .order_by(VideoClip.created_at.desc())
    )
    result = await db.execute(stmt)
    clips = result.scalars().all()

    clip_items = [VideoClipListItem.model_validate(clip) for clip in clips]

    return VideoClipsResponse(video_id=video_id, clips=clip_items)


# ============================================
# PLAYER-SPECIFIC CLIPS ENDPOINT
# ============================================


@router.get(
    "/players/{player_id}/clips",
    response_model=VideoClipsResponse,
    summary="List player clips",
    description="Retrieve all clips associated with a specific player.",
)
async def list_player_clips(
    player_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> VideoClipsResponse:
    """List all clips for a player."""
    # Find all events for this player
    events_stmt = select(VideoEvent.id).where(
        VideoEvent.player_id == player_id,
        VideoEvent.tenant_id == current_user.organization_id,
    )
    result = await db.execute(events_stmt)
    event_ids = [row[0] for row in result.all()]

    if not event_ids:
        return VideoClipsResponse(player_id=player_id, clips=[])

    # Find clips for these events
    clips_stmt = (
        select(VideoClip)
        .where(
            VideoClip.event_id.in_(event_ids),
            VideoClip.tenant_id == current_user.organization_id,
        )
        .order_by(VideoClip.created_at.desc())
    )
    clips_result = await db.execute(clips_stmt)
    clips = clips_result.scalars().all()

    clip_items = [VideoClipListItem.model_validate(clip) for clip in clips]

    return VideoClipsResponse(player_id=player_id, clips=clip_items)
