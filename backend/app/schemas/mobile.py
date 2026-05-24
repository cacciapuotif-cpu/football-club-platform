"""Schemas for the dedicated mobile API surface."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class MobileOrganizationSummary(BaseModel):
    id: UUID
    name: str
    slug: str


class MobileUserSummary(BaseModel):
    id: UUID
    full_name: str
    email: str
    role: str


class MobileAuthResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: MobileUserSummary
    organization: MobileOrganizationSummary


class MobileRefreshRequest(BaseModel):
    refresh_token: str


class MobileLoginRequest(BaseModel):
    email: EmailStr
    password: str


class MobileMeResponse(BaseModel):
    user: MobileUserSummary
    organization: MobileOrganizationSummary
    permissions: list[str]


class MobileDashboardCards(BaseModel):
    players_monitored: int
    checkins_completed_pct: int
    high_risk_players: int
    questionnaires_pending: int


class MobileDashboardHighlight(BaseModel):
    type: str
    severity: str
    title: str
    subtitle: str


class MobilePlayerListItem(BaseModel):
    id: UUID
    full_name: str
    role: str
    jersey_number: int | None = None
    team_name: str | None = None
    readiness_score: int | None = None
    readiness_source: Literal["heuristic", "analytics", "ml", "unknown"] = "unknown"
    wellness_status: Literal["ok", "attention"] = "ok"
    last_checkin_at: datetime | None = None
    active_alerts: int = 0


class MobileDashboardResponse(BaseModel):
    generated_at: datetime
    role: str
    cards: MobileDashboardCards
    highlights: list[MobileDashboardHighlight]
    focus_players: list[MobilePlayerListItem]


class MobilePlayersResponse(BaseModel):
    items: list[MobilePlayerListItem]
    page: int
    page_size: int
    total: int
    has_next: bool


class MobilePlayerProfile(BaseModel):
    id: UUID
    full_name: str
    role: str
    date_of_birth: date
    team_name: str | None = None


class MobilePlayerSnapshot(BaseModel):
    readiness_score: int | None = None
    readiness_source: Literal["heuristic", "analytics", "ml", "unknown"] = "unknown"
    wellness_status: Literal["ok", "attention"] = "ok"
    last_checkin_at: datetime | None = None
    ml_overload_probability: float | None = None
    ml_model_version: str | None = None
    active_alerts: int = 0


class MobilePlayerAlert(BaseModel):
    id: str
    severity: str
    message: str
    player_id: UUID | None = None
    player_name: str | None = None
    resolved: bool = False
    created_at: datetime | None = None


class MobilePlayerTrendPoint(BaseModel):
    date: date
    readiness_score: int | None = None
    sleep_hours: float | None = None
    fatigue: int | None = None
    stress: int | None = None


class MobilePlayerDetailResponse(BaseModel):
    profile: MobilePlayerProfile
    snapshot: MobilePlayerSnapshot
    alerts: list[MobilePlayerAlert]
    latest_trend: list[MobilePlayerTrendPoint]


class MobilePlayerTrendResponse(BaseModel):
    player_id: UUID
    range: str
    series: list[MobilePlayerTrendPoint]


class MobilePlayerInsightConfidence(BaseModel):
    lower: float
    upper: float


class MobilePlayerInsightFactor(BaseModel):
    key: str
    label: str
    impact: float
    direction: Literal["positive", "negative", "neutral"] = "neutral"


class MobilePlayerMlInsightResponse(BaseModel):
    player_id: UUID
    risk_level: str
    overload_probability: float
    confidence: MobilePlayerInsightConfidence
    factors: list[MobilePlayerInsightFactor]
    recommended_actions: list[str]
    summary: str | None = None
    model_version: str
    generated_at: datetime


class MobileCheckInRequest(BaseModel):
    player_id: UUID
    date: datetime = Field(default_factory=datetime.utcnow)
    fatigue: int = Field(..., ge=1, le=5)
    mood: int = Field(..., ge=1, le=5)
    stress: int = Field(..., ge=1, le=5)
    sleep_hours: float = Field(..., ge=0, le=12)
    notes: str | None = Field(default=None, max_length=200)


class MobileCheckInSnapshot(BaseModel):
    readiness_score: int | None = None
    status: Literal["ok", "attention"] = "ok"
    updated_at: datetime


class MobileCheckInResponse(BaseModel):
    success: bool
    entry_id: UUID
    message: str
    snapshot: MobileCheckInSnapshot


class MobileAlertsResponse(BaseModel):
    items: list[MobilePlayerAlert]


class MobileTeamItem(BaseModel):
    id: UUID
    name: str
    category: str | None = None
    season_name: str | None = None
    player_count: int = 0


class MobileTeamsResponse(BaseModel):
    items: list[MobileTeamItem]
    total: int


class MobileTeamDetailResponse(BaseModel):
    id: UUID
    name: str
    category: str | None = None
    season_name: str | None = None
    players: list[MobilePlayerListItem]
    player_count: int
