"""Tenant-safe training load ingestion endpoint."""

from __future__ import annotations

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.dependencies import get_current_user
from app.models.player import Player
from app.models.session import TrainingSession
from app.models.training_load import TrainingLoad
from app.models.user import User
from app.schemas.training_load import TrainingLoadCreate, TrainingLoadResponse

router = APIRouter()


async def _get_scoped_player(session: AsyncSession, current_user: User, player_id: UUID) -> Player:
    result = await session.execute(
        select(Player).where(
            Player.id == player_id,
            Player.organization_id == current_user.organization_id,
        )
    )
    player = result.scalar_one_or_none()
    if player is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Player not found")
    return player


async def _ensure_scoped_session(session: AsyncSession, current_user: User, session_id: UUID | None) -> None:
    if session_id is None:
        return
    result = await session.execute(
        select(TrainingSession).where(
            TrainingSession.id == session_id,
            TrainingSession.organization_id == current_user.organization_id,
        )
    )
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Training session not found")


@router.get("", response_model=list[TrainingLoadResponse])
async def list_training_loads(
    player_id: UUID | None = Query(None),
    date_from: date | None = Query(None),
    date_to: date | None = Query(None),
    limit: int = Query(100, le=500),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> list[TrainingLoadResponse]:
    stmt = select(TrainingLoad).where(TrainingLoad.org_id == current_user.organization_id)
    if player_id is not None:
        stmt = stmt.where(TrainingLoad.player_id == player_id)
    if date_from is not None:
        stmt = stmt.where(TrainingLoad.date >= date_from)
    if date_to is not None:
        stmt = stmt.where(TrainingLoad.date <= date_to)
    stmt = stmt.order_by(TrainingLoad.date.desc()).limit(limit).offset(offset)
    rows = (await session.execute(stmt)).scalars().all()
    return [TrainingLoadResponse.model_validate(row) for row in rows]


@router.post("", response_model=TrainingLoadResponse, status_code=status.HTTP_201_CREATED)
async def create_training_load(
    payload: TrainingLoadCreate,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> TrainingLoadResponse:
    await _get_scoped_player(session, current_user, payload.player_id)
    await _ensure_scoped_session(session, current_user, payload.session_id)

    training_load = TrainingLoad(
        **payload.model_dump(),
        org_id=current_user.organization_id,
        srpe_load=float(payload.duration_min * payload.rpe),
    )
    session.add(training_load)
    await session.commit()
    await session.refresh(training_load)
    return TrainingLoadResponse.model_validate(training_load)
