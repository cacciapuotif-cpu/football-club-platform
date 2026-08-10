"""Role- and tenant-scoped BFF for honest readiness and insights."""

from __future__ import annotations

from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.database import get_session
from app.dependencies import require_admin, require_staff
from app.models.player import Player
from app.models.sessions_wellness import Athlete
from app.models.team import Team
from app.models.user import User
from app.services.athlete_provisioning import provision_player_athlete
from app.services.questionnaires_bff import (
    QuestionnairesBffClient,
    get_questionnaires_bff_client,
)

router = APIRouter()


class FactorRead(BaseModel):
    code: str
    direction: Literal["below", "normal", "above"]
    vs_baseline: float


class ReadinessRead(BaseModel):
    athlete_id: UUID
    as_of: date
    state: Literal[
        "green",
        "amber",
        "red",
        "baseline",
        "insufficient_data",
    ]
    baseline_ready: bool
    days_remaining: int | None
    factors: list[FactorRead]


class ForecastPointRead(BaseModel):
    horizon_date: date
    point: float
    lower: float
    upper: float


class ForecastRead(BaseModel):
    target: Literal["readiness", "wellness_index", "srpe_load", "acwr_ewma"]
    model: str | None
    status: Literal["validated", "unvalidated", "baseline"]
    days_remaining: int | None
    points: list[ForecastPointRead]


class BaselineMetricRead(BaseModel):
    code: str
    current: float | None
    baseline_mean: float | None
    baseline_sd: float | None
    z: float | None
    vs_normal: Literal["below", "normal", "above"] | None
    baseline_ready: bool


class MetricsRead(BaseModel):
    athlete_id: UUID
    as_of: date
    metrics: list[BaselineMetricRead]


class InsightOverlayPointRead(BaseModel):
    date: date
    value: float


class InsightOverlaySeriesRead(BaseModel):
    code: str
    label: str
    points: list[InsightOverlayPointRead]


class InsightOverlayRead(BaseModel):
    unit: Literal["z_score"]
    series: list[InsightOverlaySeriesRead] = Field(min_length=2, max_length=2)


class InsightCardRead(BaseModel):
    athlete_id: UUID
    athlete_name: str
    headline: str
    overlay: InsightOverlayRead
    drill_down_url: str


class InsightFeedRead(BaseModel):
    cold_start: bool
    days_remaining: int | None
    cards: list[InsightCardRead]


class DispatchSummaryRead(BaseModel):
    window: str
    sent: int
    delivered: int | None
    opted_out: int
    failed: int
    responded: int
    response_rate: float | None
    unattributed: int = 0


class RosterProvisioningRead(BaseModel):
    team_id: UUID
    provisioned: int
    skipped_without_team: int


async def _scoped_athlete(
    session: AsyncSession,
    current_user: User,
    athlete_id: UUID,
) -> Athlete:
    athlete = (
        await session.execute(
            select(Athlete).where(
                Athlete.athlete_id == athlete_id,
                Athlete.tenant_id == current_user.organization_id,
            )
        )
    ).scalar_one_or_none()
    if athlete is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Athlete not found")
    return athlete


async def _scoped_team(
    session: AsyncSession,
    current_user: User,
    team_id: UUID,
) -> Team:
    team = (
        await session.execute(
            select(Team).where(
                Team.id == team_id,
                Team.organization_id == current_user.organization_id,
            )
        )
    ).scalar_one_or_none()
    if team is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
    return team


@router.get("/athletes/{athlete_id}/readiness", response_model=ReadinessRead)
async def athlete_readiness(
    athlete_id: UUID,
    current_user: User = Depends(require_staff),
    session: AsyncSession = Depends(get_session),
    client: QuestionnairesBffClient = Depends(get_questionnaires_bff_client),
) -> ReadinessRead:
    await _scoped_athlete(session, current_user, athlete_id)
    payload = await client.readiness(athlete_id, current_user.id)
    return ReadinessRead.model_validate(payload)


@router.get("/athletes/{athlete_id}/metrics", response_model=MetricsRead)
async def athlete_baseline_metrics(
    athlete_id: UUID,
    current_user: User = Depends(require_staff),
    session: AsyncSession = Depends(get_session),
    client: QuestionnairesBffClient = Depends(get_questionnaires_bff_client),
) -> MetricsRead:
    await _scoped_athlete(session, current_user, athlete_id)
    payload = await client.metrics(athlete_id, current_user.id)
    return MetricsRead.model_validate(payload)


@router.get("/athletes/{athlete_id}/forecast", response_model=ForecastRead)
async def athlete_forecast(
    athlete_id: UUID,
    current_user: User = Depends(require_staff),
    session: AsyncSession = Depends(get_session),
    client: QuestionnairesBffClient = Depends(get_questionnaires_bff_client),
    target: Annotated[
        Literal["readiness", "wellness_index", "srpe_load", "acwr_ewma"],
        Query(),
    ] = "readiness",
) -> ForecastRead:
    await _scoped_athlete(session, current_user, athlete_id)
    payload = await client.forecast(athlete_id, current_user.id, target)
    result = ForecastRead.model_validate(payload)
    if result.status != "validated" and result.points:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="unvalidated forecast contained points",
        )
    return result


@router.get("/insights/today", response_model=InsightFeedRead)
async def today_insights(
    team_id: Annotated[UUID, Query()],
    current_user: User = Depends(require_staff),
    session: AsyncSession = Depends(get_session),
    client: QuestionnairesBffClient = Depends(get_questionnaires_bff_client),
) -> InsightFeedRead:
    await _scoped_team(session, current_user, team_id)
    payload = await client.insights(team_id, current_user.id)
    source_cards = payload.get("cards")
    if not isinstance(source_cards, list):
        raise HTTPException(status_code=502, detail="invalid insight feed response")
    if bool(payload.get("cold_start")) and source_cards:
        raise HTTPException(status_code=502, detail="cold-start insight feed contained cards")
    athlete_ids = []
    for card in source_cards:
        try:
            athlete_ids.append(UUID(str(card["athlete_id"])))
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(status_code=502, detail="invalid insight card") from exc

    names: dict[UUID, str] = {}
    if athlete_ids:
        rows = (
            await session.execute(
                select(Athlete, Player)
                .join(Player, Player.id == Athlete.player_id)
                .where(
                    Athlete.tenant_id == current_user.organization_id,
                    Player.organization_id == current_user.organization_id,
                    Athlete.athlete_id.in_(athlete_ids),
                )
            )
        ).all()
        for athlete, player in rows:
            initial = f"{player.first_name[:1]}. " if player.first_name else ""
            names[athlete.athlete_id] = f"{initial}{player.last_name}".strip()

    cards = []
    for card, athlete_id in zip(source_cards, athlete_ids, strict=True):
        athlete_name = names.get(athlete_id)
        if athlete_name is None:
            # Never leak a cross-tenant upstream card or invent an identity.
            continue
        try:
            cards.append(
                InsightCardRead(
                    athlete_id=athlete_id,
                    athlete_name=athlete_name,
                    headline=str(card["headline"]),
                    overlay=card.get("overlay"),
                    drill_down_url=f"/athletes/{athlete_id}",
                )
            )
        except (KeyError, TypeError, ValidationError) as exc:
            raise HTTPException(status_code=502, detail="invalid insight card") from exc
    return InsightFeedRead(
        cold_start=bool(payload.get("cold_start")),
        days_remaining=payload.get("days_remaining"),
        cards=cards,
    )


@router.get(
    "/questionnaires/dispatch-summary",
    response_model=DispatchSummaryRead,
)
async def questionnaire_dispatch_summary(
    team_id: Annotated[UUID, Query()],
    current_user: User = Depends(require_staff),
    session: AsyncSession = Depends(get_session),
    client: QuestionnairesBffClient = Depends(get_questionnaires_bff_client),
    window: Annotated[str, Query(pattern=r"^[1-9][0-9]{0,2}d$")] = "7d",
) -> DispatchSummaryRead:
    await _scoped_team(session, current_user, team_id)
    payload = await client.dispatch_summary(team_id, current_user.id, window)
    return DispatchSummaryRead.model_validate(payload)


@router.post(
    "/questionnaires/provisioning/teams/{team_id}",
    response_model=RosterProvisioningRead,
)
async def provision_questionnaire_roster(
    team_id: UUID,
    current_user: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
    client: QuestionnairesBffClient = Depends(get_questionnaires_bff_client),
) -> RosterProvisioningRead:
    """Idempotently reconcile one platform roster into the questionnaire core."""

    await _scoped_team(session, current_user, team_id)
    rows = (
        await session.execute(
            select(Player, Athlete)
            .join(Athlete, Athlete.player_id == Player.id)
            .where(
                Player.organization_id == current_user.organization_id,
                Athlete.tenant_id == current_user.organization_id,
                Player.team_id == team_id,
            )
            .order_by(Athlete.athlete_id)
        )
    ).all()
    provisioned = 0
    skipped = 0
    for player, athlete in rows:
        result = await provision_player_athlete(client, player, athlete)
        if result is None:
            skipped += 1
        else:
            provisioned += 1
    return RosterProvisioningRead(
        team_id=team_id,
        provisioned=provisioned,
        skipped_without_team=skipped,
    )
