"""Role- and tenant-scoped BFF for honest readiness and insights."""

from __future__ import annotations

import unicodedata
from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field, ValidationError, model_validator
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.database import get_session
from app.dependencies import require_admin, require_staff
from app.models.player import Player
from app.models.sessions_wellness import Athlete
from app.models.team import Team
from app.models.user import User
from app.schemas.baseline import AthleteBaselineMetrics
from app.services.athlete_provisioning import provision_player_athlete
from app.services.questionnaires_bff import (
    QuestionnairesBffClient,
    get_questionnaires_bff_client,
)
from app.services.recommendations import LOW_VS_TEAM, team_objective_insights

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
    target: Literal[
        "readiness",
        "wellness_index",
        "srpe_load",
        "acwr_ewma",
        "external_load_distance",
    ]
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
    athlete_name: str
    headline: str
    overlay: InsightOverlayRead
    drill_down_url: str


class ObjectiveInsightCardRead(BaseModel):
    athlete_id: UUID
    athlete_name: str
    team_name: str
    metric: Literal[
        "total_distance",
        "top_speed",
        "hsr",
        "touches_per_min",
        "work_rate",
    ]
    priority: Literal["low"]
    message: str
    coach_note: str
    evidence: str
    ratio: float = Field(ge=0, lt=LOW_VS_TEAM)
    drill_down_url: str


class InsightFeedRead(BaseModel):
    cold_start: bool
    days_remaining: int | None
    cards: list[InsightCardRead]
    objective_cards: list[ObjectiveInsightCardRead] = Field(default_factory=list)


class CatalogQuestionRead(BaseModel):
    code: str
    text: str
    scale: Literal["likert5", "cr10", "numeric", "choice"]
    min: float | None
    max: float | None
    reverse_scored: bool
    order: int


class QuestionnaireCatalogRead(BaseModel):
    id: UUID
    code: str
    name: str
    type: Literal["daily_wellness", "srpe", "weekly_psych", "monthly"]
    version: str
    is_active: bool
    questions: list[CatalogQuestionRead]


class WhatsAppCapabilityRead(BaseModel):
    channel: Literal["whatsapp"]
    provider: str
    status: Literal["ready", "disabled", "misconfigured", "test_only"]
    template_configured: bool
    required_consents: list[
        Literal[
            "processing",
            "art9_special",
            "minor_guardian_if_minor",
            "whatsapp_optin",
        ]
    ]


class DispatchSummaryRead(BaseModel):
    window: str
    sent: int = Field(ge=0)
    delivered: int | None = Field(default=None, ge=0)
    opted_out: int = Field(ge=0)
    failed: int = Field(ge=0)
    responded: int = Field(ge=0)
    response_rate: float | None = Field(default=None, ge=0, le=1)
    unattributed: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def validate_honest_empty_state(self) -> DispatchSummaryRead:
        attributed_counts = (
            self.sent,
            self.delivered or 0,
            self.opted_out,
            self.failed,
            self.responded,
        )
        if self.response_rate is None and any(attributed_counts):
            raise ValueError("response_rate may be null only without attributed targets")
        if self.response_rate is not None and not any(attributed_counts):
            raise ValueError("response_rate requires at least one attributed target")
        return self


class AnchoredAssistantRequest(BaseModel):
    team_id: UUID
    athlete_id: UUID | None = None
    prompt: str = Field(min_length=1, max_length=400)


class AnchoredAssistantEvidence(BaseModel):
    kind: Literal["readiness", "forecast", "gated_insight"]
    label: str
    status: str


class AnchoredAssistantRead(BaseModel):
    status: Literal["grounded", "no_data"]
    answer: str
    caveats: list[str]
    evidence: list[AnchoredAssistantEvidence]


class RosterProvisioningRead(BaseModel):
    team_id: UUID
    provisioned: int
    skipped_without_team: int


_ASSISTANT_BLOCKED_TERMS = (
    "%",
    "infortun",
    "injury",
    "lesion",
    "trauma",
    "patolog",
    "medical",
    "medic",
    "farsi male",
    "faccia male",
    "diagnos",
    "prognos",
    "probabil",
    "possibilit",
    "chance",
    "likelihood",
    "odds",
    "percent",
    "rischio",
    "rischi",
    "causa",
    "provoca",
    "determina",
    "dovuto a",
    "deriva da",
    "porta a",
    "leads to",
    "caused by",
    "because of",
)

_READINESS_LABELS = {
    "green": "verde",
    "amber": "ambra",
    "red": "rossa",
}

_FACTOR_LABELS = {
    ("wellness_z", "below"): "wellness sotto il suo normale",
    ("wellness_z", "above"): "wellness sopra il suo normale",
    ("srpe_load", "below"): "carico sotto il suo normale",
    ("srpe_load", "above"): "carico sopra il suo normale",
    ("sprint_distance", "below"): "distanza sprint sotto il suo normale",
    ("sprint_distance", "above"): "distanza sprint sopra il suo normale",
    ("acwr_ewma", "below"): "trend di carico sotto il suo riferimento",
    ("acwr_ewma", "above"): "trend di carico sopra il suo riferimento",
}


def _assistant_scope(prompt: str) -> Literal[
    "readiness", "forecast", "gated_insight", "unsupported"
]:
    normalized = " ".join(unicodedata.normalize("NFKC", prompt).casefold().split())
    if _contains_blocked_claim(normalized):
        return "unsupported"
    if any(term in normalized for term in ("forecast", "proiez", "futuro")):
        return "forecast"
    if any(
        term in normalized
        for term in ("insight", "alert", "consigl", "oggi", "squadra")
    ):
        return "gated_insight"
    if any(
        term in normalized
        for term in ("readiness", "pronto", "sta ", "stato", "fattor", "perch")
    ):
        return "readiness"
    return "unsupported"


def _contains_blocked_claim(text: str) -> bool:
    normalized = " ".join(unicodedata.normalize("NFKC", text).casefold().split())
    return any(term in normalized for term in _ASSISTANT_BLOCKED_TERMS)


def _assistant_no_data(*caveats: str) -> AnchoredAssistantRead:
    return AnchoredAssistantRead(
        status="no_data",
        answer="Nessun dato.",
        caveats=list(caveats) or ["La richiesta non coincide con un dato validato."],
        evidence=[],
    )


def _readiness_answer(readiness: ReadinessRead) -> AnchoredAssistantRead:
    if readiness.state == "baseline":
        return _assistant_no_data(
            f"Baseline in costruzione: mancano {readiness.days_remaining or 0} giorni.",
        )
    if readiness.state == "insufficient_data" or not readiness.baseline_ready:
        return _assistant_no_data("Readiness non disponibile con dati sufficienti.")

    factors = [
        _FACTOR_LABELS.get((factor.code, factor.direction))
        for factor in readiness.factors
    ]
    described_factors = [factor for factor in factors if factor]
    factor_text = (
        f" Fattori associati: {', '.join(described_factors)}."
        if described_factors
        else " Nessun fattore oltre soglia."
    )
    label = _READINESS_LABELS[readiness.state]
    return AnchoredAssistantRead(
        status="grounded",
        answer=(
            f"Readiness {label} al {readiness.as_of.isoformat()}."
            f"{factor_text}"
        ),
        caveats=["Descrizione associativa rispetto al baseline individuale, non causale."],
        evidence=[
            AnchoredAssistantEvidence(
                kind="readiness",
                label="Readiness onesta",
                status=readiness.state,
            )
        ],
    )


def _forecast_answer(forecast: ForecastRead) -> AnchoredAssistantRead:
    if forecast.status != "validated" or not forecast.points:
        caveat = (
            "Baseline in costruzione."
            if forecast.status == "baseline"
            else "La proiezione non ha un backtest valido corrente."
        )
        return _assistant_no_data(caveat)
    return AnchoredAssistantRead(
        status="grounded",
        answer=(
            "È disponibile una proiezione readiness validata con intervalli "
            f"di incertezza per {len(forecast.points)} orizzonti."
        ),
        caveats=["Proiezione con incertezza, non previsione certa."],
        evidence=[
            AnchoredAssistantEvidence(
                kind="forecast",
                label="Forecast readiness",
                status="validated",
            )
        ],
    )


def _insight_answer(
    feed: InsightFeedRead,
    athlete_id: UUID | None,
) -> AnchoredAssistantRead:
    psychological_cards = [
        card for card in feed.cards if athlete_id is None or card.athlete_id == athlete_id
    ]
    objective_cards = [
        card
        for card in feed.objective_cards
        if athlete_id is None or card.athlete_id == athlete_id
    ]
    if not psychological_cards and not objective_cards and feed.cold_start:
        return _assistant_no_data(
            f"Baseline psicologico in costruzione: mancano "
            f"{feed.days_remaining or 0} giorni.",
        )
    if not psychological_cards and not objective_cards:
        return AnchoredAssistantRead(
            status="grounded",
            answer="Nessun insight gated ammesso oggi.",
            caveats=["Il feed mostra solo associazioni persistenti oltre il gate."],
            evidence=[
                AnchoredAssistantEvidence(
                    kind="gated_insight",
                    label="Feed insight",
                    status="empty",
                )
            ],
        )
    admitted_texts = [card.headline for card in psychological_cards]
    admitted_texts.extend(card.message for card in objective_cards)
    if any(_contains_blocked_claim(text) for text in admitted_texts):
        return _assistant_no_data("Il contenuto ricevuto non supera il vincolo assistente.")
    admitted_count = len(psychological_cards) + len(objective_cards)
    return AnchoredAssistantRead(
        status="grounded",
        answer=(
            f"Sono presenti {admitted_count} insight gated ammessi oggi. "
            "Consulta la vista Da notare per il dettaglio validato."
        ),
        caveats=[
            "Le card indicano associazioni persistenti da verificare, non spiegazioni causali."
        ],
        evidence=[
            AnchoredAssistantEvidence(
                kind="gated_insight",
                label="Feed insight gated",
                status="admitted",
            )
        ],
    )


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


@router.get("/athletes/{athlete_id}/metrics", response_model=AthleteBaselineMetrics)
async def athlete_baseline_metrics(
    athlete_id: UUID,
    current_user: User = Depends(require_staff),
    session: AsyncSession = Depends(get_session),
    client: QuestionnairesBffClient = Depends(get_questionnaires_bff_client),
    as_of: Annotated[date | None, Query()] = None,
) -> AthleteBaselineMetrics:
    await _scoped_athlete(session, current_user, athlete_id)
    payload = await client.metrics(athlete_id, current_user.id, as_of=as_of)
    return AthleteBaselineMetrics.model_validate(payload)


@router.get("/athletes/{athlete_id}/forecast", response_model=ForecastRead)
async def athlete_forecast(
    athlete_id: UUID,
    current_user: User = Depends(require_staff),
    session: AsyncSession = Depends(get_session),
    client: QuestionnairesBffClient = Depends(get_questionnaires_bff_client),
    target: Annotated[
        Literal[
            "readiness",
            "wellness_index",
            "srpe_load",
            "acwr_ewma",
            "external_load_distance",
        ],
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
    try:
        objective_cards = [
            ObjectiveInsightCardRead.model_validate(item)
            for item in await team_objective_insights(
                session,
                None,
                current_user.organization_id,
            )
        ]
    except (TypeError, ValidationError) as exc:
        raise HTTPException(status_code=502, detail="invalid objective insight card") from exc
    return InsightFeedRead(
        cold_start=bool(payload.get("cold_start")),
        days_remaining=payload.get("days_remaining"),
        cards=cards,
        objective_cards=objective_cards,
    )


@router.get(
    "/questionnaires/catalog",
    response_model=list[QuestionnaireCatalogRead],
)
async def questionnaire_catalog(
    current_user: User = Depends(require_staff),
    client: QuestionnairesBffClient = Depends(get_questionnaires_bff_client),
) -> list[QuestionnaireCatalogRead]:
    payload = await client.questionnaire_catalog(current_user.id)
    try:
        return [QuestionnaireCatalogRead.model_validate(item) for item in payload]
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="invalid questionnaire catalog response",
        ) from exc


@router.get(
    "/questionnaires/dispatch-capability",
    response_model=WhatsAppCapabilityRead,
)
async def whatsapp_dispatch_capability(
    current_user: User = Depends(require_staff),
    client: QuestionnairesBffClient = Depends(get_questionnaires_bff_client),
) -> WhatsAppCapabilityRead:
    payload = await client.dispatch_capability(current_user.id)
    try:
        return WhatsAppCapabilityRead.model_validate(payload)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="invalid WhatsApp capability response",
        ) from exc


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


@router.post("/insights/assistant", response_model=AnchoredAssistantRead)
async def anchored_insight_assistant(
    request: AnchoredAssistantRequest,
    current_user: User = Depends(require_staff),
    session: AsyncSession = Depends(get_session),
    client: QuestionnairesBffClient = Depends(get_questionnaires_bff_client),
) -> AnchoredAssistantRead:
    """Answer only from the three honest, already validated contracts.

    This is intentionally not an open-ended LLM endpoint. The prompt selects a
    fixed server-side view; it is never interpolated into the answer.
    """

    scope = _assistant_scope(request.prompt)
    if scope == "gated_insight":
        feed = await today_insights(
            request.team_id,
            current_user,
            session,
            client,
        )
        return _insight_answer(feed, request.athlete_id)

    await _scoped_team(session, current_user, request.team_id)
    if scope == "unsupported":
        return _assistant_no_data("La richiesta non coincide con un dato validato.")
    if request.athlete_id is None:
        return _assistant_no_data("Seleziona un atleta con identità riconciliata.")

    await _scoped_athlete(session, current_user, request.athlete_id)
    if scope == "readiness":
        try:
            payload = await client.readiness(request.athlete_id, current_user.id)
            readiness = ReadinessRead.model_validate(payload)
        except (HTTPException, ValidationError):
            return _assistant_no_data("Readiness non disponibile con dati validati.")
        if readiness.athlete_id != request.athlete_id:
            return _assistant_no_data("La readiness ricevuta non coincide con l'atleta richiesto.")
        return _readiness_answer(readiness)

    try:
        payload = await client.forecast(
            request.athlete_id,
            current_user.id,
            "readiness",
        )
        forecast = ForecastRead.model_validate(payload)
    except (HTTPException, ValidationError):
        return _assistant_no_data("Forecast non disponibile con dati validati.")
    if forecast.status != "validated" and forecast.points:
        return _assistant_no_data("Il forecast ricevuto viola il contratto di validazione.")
    return _forecast_answer(forecast)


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
