"""Sessions API - read, create, and update endpoints."""

from datetime import datetime, timedelta
from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.dependencies import get_current_user
from app.models.sessions_wellness import (
    Alert,
    Prediction,
    Session,
    SessionParticipation,
    SessionType,
    WellnessReading,
)
from app.models.user import User
from app.schemas.sessions_wellness import (
    SessionDetail,
    SessionListItem,
    SessionParticipationItem,
    SessionsPage,
    SessionWellnessSnapshot,
    SnapshotAlert,
    SnapshotPrediction,
    WellnessMetricPoint,
)
from app.services.baseline_metrics import read_metrics_many_fail_closed
from app.services.questionnaires_bff import (
    QuestionnairesBffClient,
    get_questionnaires_bff_client,
)

router = APIRouter()


class SessionUpdatePayload(BaseModel):
    team_id: UUID
    type: SessionType
    start_ts: datetime
    end_ts: datetime | None = None
    rpe_avg: float | None = None
    load: float | None = None
    notes: str | None = None


class SessionCreatePayload(BaseModel):
    team_id: UUID
    session_date: datetime | None = None
    session_type: str | None = None
    duration_min: int | None = None
    focus: str | None = None
    description: str | None = None
    planned_intensity: float | None = None
    start_ts: datetime | None = None
    end_ts: datetime | None = None
    type: SessionType | None = None
    rpe_avg: float | None = None
    load: float | None = None
    notes: str | None = None


def _normalize_session_type(raw_type: str | SessionType | None) -> SessionType:
    if isinstance(raw_type, SessionType):
        return raw_type
    normalized = (raw_type or "training").strip().lower()
    mapping = {
        "training": SessionType.TRAINING,
        "friendly": SessionType.MATCH,
        "match": SessionType.MATCH,
        "recovery": SessionType.RECOVERY,
        "gym": SessionType.RECOVERY,
        "tactical": SessionType.OTHER,
        "other": SessionType.OTHER,
    }
    return mapping.get(normalized, SessionType.TRAINING)


@router.post(
    "/",
    response_model=SessionListItem,
    status_code=status.HTTP_201_CREATED,
    summary="Create session",
    description="Create a session from the frontend-compatible payload.",
)
async def create_session(
    payload: SessionCreatePayload,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> SessionListItem:
    session_type = payload.type or _normalize_session_type(payload.session_type)
    start_ts = payload.start_ts or payload.session_date
    if start_ts is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="session_date or start_ts is required",
        )

    duration_min = payload.duration_min or 90
    end_ts = payload.end_ts or (start_ts + timedelta(minutes=duration_min))
    if end_ts < start_ts:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="end_ts must be greater than or equal to start_ts",
        )

    computed_rpe = payload.rpe_avg if payload.rpe_avg is not None else payload.planned_intensity
    computed_load = payload.load
    if computed_load is None and computed_rpe is not None:
        computed_load = round(computed_rpe * duration_min, 2)

    notes_parts = [part.strip() for part in [payload.focus, payload.description, payload.notes] if part and part.strip()]
    session_row = Session(
        tenant_id=current_user.organization_id,
        team_id=payload.team_id,
        type=session_type,
        start_ts=start_ts,
        end_ts=end_ts,
        rpe_avg=computed_rpe,
        load=computed_load,
        notes=" · ".join(notes_parts) if notes_parts else None,
    )

    db.add(session_row)
    await db.commit()
    await db.refresh(session_row)
    return SessionListItem.model_validate(session_row)


@router.get(
    "/",
    response_model=SessionsPage,
    summary="List sessions",
    description="Return paginated sessions filtered by team, type, and date window.",
)
async def list_sessions(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
    team_id: UUID | None = Query(None, alias="teamId"),
    session_type: Optional[str] = Query(None, alias="type", description="Session type (training, match, recovery, other)"),
    from_ts: Optional[datetime] = Query(None, alias="from"),
    to_ts: Optional[datetime] = Query(None, alias="to"),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, alias="pageSize", ge=1, le=200),
) -> SessionsPage:
    filters = [Session.tenant_id == current_user.organization_id]

    if team_id:
        filters.append(Session.team_id == team_id)

    if session_type:
        try:
            session_type_enum = SessionType(session_type.lower())
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Unsupported session type: {session_type}",
            ) from exc
        filters.append(Session.type == session_type_enum)

    if from_ts:
        filters.append(Session.start_ts >= from_ts)
    if to_ts:
        filters.append(Session.start_ts <= to_ts)

    count_stmt = select(func.count()).select_from(Session).where(*filters)
    total = (await db.execute(count_stmt)).scalar_one()

    offset = (page - 1) * page_size

    data_stmt = (
        select(Session)
        .where(*filters)
        .order_by(Session.start_ts.desc())
        .offset(offset)
        .limit(page_size)
    )
    result = await db.execute(data_stmt)
    sessions = result.scalars().all()

    items = [SessionListItem.model_validate(obj) for obj in sessions]
    has_next = offset + len(items) < total

    return SessionsPage(
        items=items,
        page=page,
        page_size=page_size,
        total=total,
        has_next=has_next,
    )


@router.get(
    "/{session_id}",
    response_model=SessionDetail,
    summary="Get session detail",
    description="Retrieve session metadata and participation for the specified session.",
)
async def get_session_detail(
    session_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
    baseline_client: Annotated[
        QuestionnairesBffClient,
        Depends(get_questionnaires_bff_client),
    ],
) -> SessionDetail:
    session_stmt = select(Session).where(
        Session.session_id == session_id,
        Session.tenant_id == current_user.organization_id,
    )
    result = await db.execute(session_stmt)
    session_row = result.scalar_one_or_none()
    if not session_row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    participation_stmt = select(SessionParticipation).where(
        SessionParticipation.session_id == session_id,
        SessionParticipation.tenant_id == current_user.organization_id,
    )
    participation_rows = (await db.execute(participation_stmt)).scalars().all()

    metric_results = await read_metrics_many_fail_closed(
        baseline_client,
        requests=(
            (row.athlete_id, session_row.start_ts.date())
            for row in participation_rows
        ),
        actor_id=current_user.id,
    )
    metrics_by_athlete = {
        metric_result.athlete_id: metric_result.metrics
        for metric_result in metric_results
    }

    return SessionDetail(
        session=SessionListItem.model_validate(session_row),
        participation=[
            SessionParticipationItem.model_validate(row).model_copy(
                update={"metrics": metrics_by_athlete.get(row.athlete_id, [])}
            )
            for row in participation_rows
        ],
    )


@router.patch(
    "/{session_id}",
    response_model=SessionListItem,
    summary="Update session",
    description="Update session metadata for the specified session.",
)
async def update_session(
    session_id: UUID,
    payload: SessionUpdatePayload,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> SessionListItem:
    session_stmt = select(Session).where(
        Session.session_id == session_id,
        Session.tenant_id == current_user.organization_id,
    )
    session_row = (await db.execute(session_stmt)).scalar_one_or_none()
    if not session_row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    if payload.end_ts and payload.end_ts < payload.start_ts:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="end_ts must be greater than or equal to start_ts",
        )

    session_row.team_id = payload.team_id
    session_row.type = payload.type
    session_row.start_ts = payload.start_ts
    session_row.end_ts = payload.end_ts
    session_row.rpe_avg = payload.rpe_avg
    session_row.load = payload.load
    session_row.notes = payload.notes

    await db.commit()
    await db.refresh(session_row)
    return SessionListItem.model_validate(session_row)


@router.get(
    "/{session_id}/wellness_snapshot",
    response_model=SessionWellnessSnapshot,
    summary="Session wellness snapshot",
    description="Summarise wellness metrics, predictions, and alerts around the session window for participating athletes.",
)
async def get_session_wellness_snapshot(
    session_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
    window_days: int = Query(2, ge=1, le=7),
) -> SessionWellnessSnapshot:
    session_stmt = select(Session).where(
        Session.session_id == session_id,
        Session.tenant_id == current_user.organization_id,
    )
    result = await db.execute(session_stmt)
    session_row = result.scalar_one_or_none()
    if not session_row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    participation_stmt = select(SessionParticipation).where(
        SessionParticipation.session_id == session_id,
        SessionParticipation.tenant_id == current_user.organization_id,
    )
    participation_rows = (await db.execute(participation_stmt)).scalars().all()
    athlete_ids = [row.athlete_id for row in participation_rows]

    window_start = session_row.start_ts - timedelta(days=window_days)
    window_end = session_row.start_ts + timedelta(days=window_days)

    metrics: list[WellnessMetricPoint] = []
    predictions: list[SnapshotPrediction] = []
    alerts: list[SnapshotAlert] = []

    if athlete_ids:
        metrics_stmt = select(WellnessReading).where(
            WellnessReading.tenant_id == current_user.organization_id,
            WellnessReading.athlete_id.in_(athlete_ids),
            WellnessReading.event_ts >= window_start,
            WellnessReading.event_ts <= window_end,
            WellnessReading.is_synthetic == False,  # noqa: E712
        )
        metric_rows = (await db.execute(metrics_stmt)).scalars().all()
        metrics = [
            WellnessMetricPoint.model_validate(
                {
                    "athlete_id": row.athlete_id,
                    "metric": row.metric,
                    "value": row.value,
                    "unit": row.unit,
                    "event_ts": row.event_ts,
                }
            )
            for row in metric_rows
        ]

        predictions_stmt = select(Prediction).where(
            Prediction.tenant_id == current_user.organization_id,
            Prediction.athlete_id.in_(athlete_ids),
            Prediction.event_ts >= window_start,
            Prediction.event_ts <= window_end,
        )
        prediction_rows = (await db.execute(predictions_stmt)).scalars().all()
        predictions = [
            SnapshotPrediction.model_validate(
                {
                    "athlete_id": row.athlete_id,
                    "score": row.score,
                    "severity": row.severity,
                    "model_version": row.model_version,
                    "event_ts": row.event_ts,
                    "drivers": row.drivers,
                }
            )
            for row in prediction_rows
        ]

        alerts_stmt = select(Alert).where(
            Alert.tenant_id == current_user.organization_id,
            Alert.athlete_id.in_(athlete_ids),
            Alert.opened_at >= window_start,
            Alert.opened_at <= window_end,
        )
        alert_rows = (await db.execute(alerts_stmt)).scalars().all()
        alerts = [
            SnapshotAlert.model_validate(
                {
                    "id": row.id,
                    "athlete_id": row.athlete_id,
                    "session_id": row.session_id,
                    "status": row.status,
                    "severity": row.severity,
                    "opened_at": row.opened_at,
                    "closed_at": row.closed_at,
                    "policy_id": row.policy_id,
                }
            )
            for row in alert_rows
        ]

    return SessionWellnessSnapshot(
        session_id=session_id,
        window_days=window_days,
        window_start=window_start,
        window_end=window_end,
        athletes=athlete_ids,
        metrics=metrics,
        predictions=predictions,
        alerts=alerts,
    )
