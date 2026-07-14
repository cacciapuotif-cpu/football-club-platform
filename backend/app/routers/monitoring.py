"""Heuristic risk monitoring endpoints.

Transparent rule-based assessment (ACWR, symmetry, load, wellness).
Explicitly labeled as monitoring, not ML injury prediction.
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.dependencies import get_current_user
from app.models.player import Player
from app.models.user import User
from app.services.recommendations import build_recommendations
from app.services.risk_monitor import DISCLAIMER, assess_player, assess_team

router = APIRouter()


async def _scoped_player(session: AsyncSession, current_user: User, player_id: UUID) -> Player:
    player = (
        await session.execute(
            select(Player).where(
                Player.id == player_id,
                Player.organization_id == current_user.organization_id,
            )
        )
    ).scalar_one_or_none()
    if player is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Player not found")
    return player


@router.get("/risk")
async def team_risk_overview(
    team_id: UUID | None = Query(None),
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Team-wide heuristic risk board, most at-risk players first."""
    assessments = await assess_team(session, current_user.organization_id, team_id)
    return {
        "type": "heuristic_monitoring",
        "disclaimer": DISCLAIMER,
        "players_assessed": len(assessments),
        "high": sum(1 for a in assessments if a.level == "high"),
        "caution": sum(1 for a in assessments if a.level == "caution"),
        "players": [a.as_dict() for a in assessments],
    }


@router.get("/risk/{player_id}")
async def player_risk_detail(
    player_id: UUID,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Single-player heuristic risk assessment with full rule breakdown."""
    player = await _scoped_player(session, current_user, player_id)

    assessment = await assess_player(
        session, player.id, f"{player.first_name} {player.last_name}", current_user.organization_id
    )
    if assessment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No feature data for this player yet",
        )
    return {
        "type": "heuristic_monitoring",
        "disclaimer": DISCLAIMER,
        **assessment.as_dict(),
    }


@router.get("/recommendations/{player_id}")
async def player_recommendations(
    player_id: UUID,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Actionable advice for one athlete: risk rules + team comparison.

    Each recommendation has an athlete message, a coach note and the
    evidence that produced it.
    """
    player = await _scoped_player(session, current_user, player_id)

    assessment = await assess_player(
        session, player.id, f"{player.first_name} {player.last_name}", current_user.organization_id
    )
    if assessment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No feature data for this player yet",
        )
    package = await build_recommendations(session, assessment)
    return {
        "type": "heuristic_monitoring",
        "disclaimer": DISCLAIMER,
        **package,
    }
