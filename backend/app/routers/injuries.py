"""Tenant-safe injury event CRUD endpoints."""

from __future__ import annotations

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.dependencies import get_current_user
from app.models.injury_event import InjuryEvent
from app.models.player import Player
from app.models.user import User
from app.schemas.injury_event import (
    InjuryEventCloseRequest,
    InjuryEventCreate,
    InjuryEventListResponse,
    InjuryEventResponse,
    InjuryEventUpdate,
)

logger = logging.getLogger(__name__)
router = APIRouter()


def _days_lost(date_onset, date_return) -> int | None:
    if date_return is None:
        return None
    return max((date_return - date_onset).days, 0)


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


async def _get_scoped_injury(session: AsyncSession, current_user: User, injury_id: UUID) -> InjuryEvent:
    result = await session.execute(
        select(InjuryEvent).where(
            InjuryEvent.id == injury_id,
            InjuryEvent.org_id == current_user.organization_id,
        )
    )
    injury = result.scalar_one_or_none()
    if injury is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Injury event not found")
    return injury


@router.get("", response_model=InjuryEventListResponse)
async def list_injuries(
    player_id: UUID | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> InjuryEventListResponse:
    query = select(InjuryEvent).where(InjuryEvent.org_id == current_user.organization_id)
    if player_id is not None:
        await _get_scoped_player(session, current_user, player_id)
        query = query.where(InjuryEvent.player_id == player_id)

    total = await session.scalar(select(func.count()).select_from(query.subquery()))
    result = await session.execute(
        query.order_by(InjuryEvent.date_onset.desc(), InjuryEvent.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return InjuryEventListResponse(
        items=[InjuryEventResponse.model_validate(item) for item in result.scalars().all()],
        total=total or 0,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=InjuryEventResponse, status_code=status.HTTP_201_CREATED)
async def create_injury(
    payload: InjuryEventCreate,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> InjuryEventResponse:
    await _get_scoped_player(session, current_user, payload.player_id)
    injury = InjuryEvent(
        **payload.model_dump(),
        org_id=current_user.organization_id,
        severity_days_lost=_days_lost(payload.date_onset, payload.date_return),
        created_by=current_user.id,
    )
    session.add(injury)
    await session.commit()
    await session.refresh(injury)
    return InjuryEventResponse.model_validate(injury)


@router.get("/{injury_id}", response_model=InjuryEventResponse)
async def get_injury(
    injury_id: UUID,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> InjuryEventResponse:
    injury = await _get_scoped_injury(session, current_user, injury_id)
    return InjuryEventResponse.model_validate(injury)


@router.patch("/{injury_id}", response_model=InjuryEventResponse)
async def update_injury(
    injury_id: UUID,
    payload: InjuryEventUpdate,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> InjuryEventResponse:
    injury = await _get_scoped_injury(session, current_user, injury_id)
    updates = payload.model_dump(exclude_unset=True)
    for key, value in updates.items():
        setattr(injury, key, value)
    if injury.date_return is not None and injury.date_return < injury.date_onset:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="date_return must be greater than or equal to date_onset")
    injury.severity_days_lost = _days_lost(injury.date_onset, injury.date_return)
    session.add(injury)
    await session.commit()
    await session.refresh(injury)
    return InjuryEventResponse.model_validate(injury)


@router.post("/{injury_id}/close", response_model=InjuryEventResponse)
async def close_injury(
    injury_id: UUID,
    payload: InjuryEventCloseRequest,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> InjuryEventResponse:
    injury = await _get_scoped_injury(session, current_user, injury_id)
    if payload.date_return < injury.date_onset:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="date_return must be greater than or equal to date_onset")
    injury.date_return = payload.date_return
    injury.severity_days_lost = _days_lost(injury.date_onset, payload.date_return)
    session.add(injury)
    await session.commit()
    await session.refresh(injury)
    return InjuryEventResponse.model_validate(injury)


@router.delete("/{injury_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
async def delete_injury(
    injury_id: UUID,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> Response:
    injury = await _get_scoped_injury(session, current_user, injury_id)
    await session.delete(injury)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
