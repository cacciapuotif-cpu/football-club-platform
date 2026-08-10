from __future__ import annotations

import re
from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import StaffPrincipal, require_bff_reader
from api.dependencies import get_core_session
from services.honest_insight_service import (
    ForecastTarget,
    dispatch_summary,
    forecast_for_athlete,
    insight_feed,
    readiness_for_athlete,
)

router = APIRouter(tags=["honest-insights"])


class MetricVsBaseline(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    code: str
    current: float | None
    baseline_mean: float | None
    baseline_sd: float | None
    z: float | None
    vs_normal: Literal["below", "within", "above"] | None
    baseline_ready: bool

    @model_validator(mode="after")
    def validate_honest_state(self) -> MetricVsBaseline:
        if self.current is None and (self.z is not None or self.vs_normal is not None):
            raise ValueError("missing current value cannot have a relative state")
        if not self.baseline_ready and (self.z is not None or self.vs_normal is not None):
            raise ValueError("an immature baseline cannot have a relative state")
        if (
            self.baseline_ready
            and self.current is not None
            and self.z is None
            and self.vs_normal != "within"
        ):
            raise ValueError("a mature non-computable z-score must be within normal")
        return self


class FactorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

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


class MetricsRead(BaseModel):
    athlete_id: UUID
    as_of: date
    metrics: list[MetricVsBaseline]


class ForecastPointRead(BaseModel):
    horizon_date: date
    point: float
    lower: float
    upper: float


class ForecastRead(BaseModel):
    target: str
    model: str | None
    status: Literal["validated", "unvalidated", "baseline"]
    days_remaining: int | None
    points: list[ForecastPointRead]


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
    athlete_name: str | None = None
    headline: str
    overlay: InsightOverlayRead
    drill_down_url: str


class InsightFeedRead(BaseModel):
    cold_start: bool
    days_remaining: int | None
    cards: list[InsightCardRead]


class DispatchSummaryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    window: str
    sent: int
    delivered: int | None
    opted_out: int
    failed: int
    responded: int
    response_rate: float | None
    unattributed: int = 0


async def _audit(
    session: AsyncSession,
    staff: StaffPrincipal,
    athlete_ids: list[UUID],
    action: str,
    context: str,
) -> None:
    if not athlete_ids:
        return
    await session.execute(
        text(
            """
            INSERT INTO audit.data_access_log
              (actor_id, action, athlete_id, response_id, context)
            VALUES
              (:actor_id, :action, :athlete_id, NULL, :context)
            """
        ),
        [
            {
                "actor_id": staff.actor_id,
                "action": action,
                "athlete_id": athlete_id,
                "context": context,
            }
            for athlete_id in dict.fromkeys(athlete_ids)
        ],
    )


@router.get("/athletes/{athlete_id}/readiness", response_model=ReadinessRead)
async def read_readiness(
    athlete_id: UUID,
    staff: Annotated[StaffPrincipal, Depends(require_bff_reader)],
    session: Annotated[AsyncSession, Depends(get_core_session)],
) -> ReadinessRead:
    result = await readiness_for_athlete(session, athlete_id, date.today())
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="athlete not found")
    await _audit(
        session,
        staff,
        [athlete_id],
        "read_readiness",
        "GET /athletes/{athlete_id}/readiness",
    )
    return ReadinessRead(
        athlete_id=result.athlete_id,
        as_of=result.as_of,
        state=result.state,
        baseline_ready=result.baseline_ready,
        days_remaining=result.days_remaining,
        factors=[FactorRead.model_validate(item) for item in result.factors],
    )


@router.get("/athletes/{athlete_id}/metrics", response_model=MetricsRead)
async def read_baseline_metrics(
    athlete_id: UUID,
    staff: Annotated[StaffPrincipal, Depends(require_bff_reader)],
    session: Annotated[AsyncSession, Depends(get_core_session)],
    as_of: Annotated[date | None, Query()] = None,
) -> MetricsRead:
    requested_date = as_of or date.today()
    readiness = await readiness_for_athlete(session, athlete_id, requested_date)
    if readiness is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="athlete not found")
    await _audit(
        session,
        staff,
        [athlete_id],
        "read_baseline_metrics",
        "GET /athletes/{athlete_id}/metrics",
    )
    return MetricsRead(
        athlete_id=athlete_id,
        as_of=readiness.as_of,
        metrics=[MetricVsBaseline.model_validate(item) for item in readiness.metrics],
    )


@router.get("/athletes/{athlete_id}/forecast", response_model=ForecastRead)
async def read_forecast(
    athlete_id: UUID,
    staff: Annotated[StaffPrincipal, Depends(require_bff_reader)],
    session: Annotated[AsyncSession, Depends(get_core_session)],
    target: Annotated[ForecastTarget, Query()] = "readiness",
) -> ForecastRead:
    result = await forecast_for_athlete(session, athlete_id, target, date.today())
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="athlete not found")
    await _audit(
        session,
        staff,
        [athlete_id],
        "read_forecast",
        "GET /athletes/{athlete_id}/forecast",
    )
    return ForecastRead(
        target=result.target,
        model=result.model,
        status=result.status,
        days_remaining=result.days_remaining,
        points=(result.points if result.status == "validated" else []),
    )


@router.get("/insights/today", response_model=InsightFeedRead)
async def read_today_insights(
    staff: Annotated[StaffPrincipal, Depends(require_bff_reader)],
    session: Annotated[AsyncSession, Depends(get_core_session)],
    team_id: Annotated[UUID, Query()],
) -> InsightFeedRead:
    result = await insight_feed(session, team_id, date.today())
    await _audit(
        session,
        staff,
        result.evaluated_athlete_ids,
        "read_insights",
        "GET /insights/today",
    )
    return InsightFeedRead(
        cold_start=result.cold_start,
        days_remaining=result.days_remaining,
        cards=[
            InsightCardRead(
                athlete_id=card.athlete_id,
                headline=card.headline,
                overlay=card.overlay,
                drill_down_url=f"/athletes/{card.athlete_id}",
            )
            for card in result.cards
        ],
    )


@router.get(
    "/questionnaires/dispatch-summary",
    response_model=DispatchSummaryRead,
)
async def read_dispatch_summary(
    _staff: Annotated[StaffPrincipal, Depends(require_bff_reader)],
    session: Annotated[AsyncSession, Depends(get_core_session)],
    team_id: Annotated[UUID, Query()],
    window: Annotated[str, Query(pattern=r"^[1-9][0-9]{0,2}d$")] = "7d",
) -> DispatchSummaryRead:
    if not re.fullmatch(r"[1-9][0-9]{0,2}d", window):
        raise HTTPException(status_code=422, detail="window must be between 1d and 999d")
    days = int(window[:-1])
    result = await dispatch_summary(session, team_id, window, days)
    return DispatchSummaryRead.model_validate(result)
