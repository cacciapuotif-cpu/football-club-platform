"""Dedicated mobile API adapters built on top of the current platform services."""

from __future__ import annotations

from datetime import date, datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.dependencies import get_current_user
from app.models.ml import MLPrediction
from app.models.organization import Organization
from app.models.player import Player
from app.models.questionnaires import Questionnaire, QuestionnaireLink
from app.models.team import Team, Season
from app.models.user import User, UserRole
from app.models.wellness import WellnessData
from app.schemas.mobile import (
    MobileCheckInRequest,
    MobileCheckInResponse,
    MobileCheckInSnapshot,
    MobileAuthResponse,
    MobileLoginRequest,
    MobileDashboardCards,
    MobileDashboardHighlight,
    MobileDashboardResponse,
    MobileMeResponse,
    MobileOrganizationSummary,
    MobilePlayerAlert,
    MobilePlayerDetailResponse,
    MobilePlayerInsightConfidence,
    MobilePlayerInsightFactor,
    MobilePlayerListItem,
    MobilePlayerMlInsightResponse,
    MobilePlayerProfile,
    MobilePlayersResponse,
    MobilePlayerSnapshot,
    MobilePlayerTrendResponse,
    MobilePlayerTrendPoint,
    MobileRefreshRequest,
    MobileUserSummary,
    MobileAlertsResponse,
    MobileTeamItem,
    MobileTeamsResponse,
    MobileTeamDetailResponse,
)
from app.services.auth_tokens import build_mobile_auth_response
from app.security import decode_token, verify_password

router = APIRouter()


def _role_name(user: User) -> str:
    return user.role.value.lower()


def _permission_set(role: UserRole) -> list[str]:
    if role in {
        UserRole.OWNER,
        UserRole.ADMIN,
        UserRole.COACH,
        UserRole.ANALYST,
        UserRole.MEDICAL,
        UserRole.PHYSIO,
        UserRole.DOCTOR,
        UserRole.PSYCHOLOGIST,
    }:
        return [
            "players:read",
            "players:write",
            "wellness:read",
            "wellness:write",
            "alerts:read",
            "dashboard:read",
        ]
    if role == UserRole.PLAYER:
        return [
            "me:read",
            "wellness:read",
            "wellness:write",
        ]
    return ["me:read"]


def _compute_readiness(
    *,
    sleep_hours: float | None,
    fatigue: int | None,
    stress: int | None,
    mood: int | None,
    doms: int | None = None,
) -> int | None:
    if all(value is None for value in [sleep_hours, fatigue, stress, mood, doms]):
        return None

    sleep_component = min(max((sleep_hours or 0.0) * 7, 0), 56)
    fatigue_penalty = (fatigue or 3) * 7
    stress_penalty = (stress or 3) * 6
    doms_penalty = (doms or 3) * 4
    mood_bonus = (mood or 3) * 5
    score = round(28 + sleep_component + mood_bonus - fatigue_penalty - stress_penalty - doms_penalty)
    return max(0, min(100, score))


def _humanize_factor_name(key: str) -> str:
    return key.replace("_", " ").strip().title()


def _build_insight_factors(prediction: MLPrediction, *, limit: int = 5) -> list[MobilePlayerInsightFactor]:
    raw_factors = prediction.local_contributions or prediction.feature_importances or {}
    sorted_items = sorted(raw_factors.items(), key=lambda item: abs(float(item[1] or 0.0)), reverse=True)

    factors: list[MobilePlayerInsightFactor] = []
    for key, value in sorted_items[:limit]:
        numeric_value = float(value or 0.0)
        if numeric_value > 0:
            direction = "positive"
        elif numeric_value < 0:
            direction = "negative"
        else:
            direction = "neutral"

        factors.append(
            MobilePlayerInsightFactor(
                key=key,
                label=_humanize_factor_name(key),
                impact=round(numeric_value, 4),
                direction=direction,
            )
        )
    return factors


def _build_recommended_actions(prediction: MLPrediction, factors: list[MobilePlayerInsightFactor]) -> list[str]:
    actions: list[str] = []
    factor_keys = {factor.key for factor in factors if factor.direction != "positive"}

    if prediction.overload_probability >= 0.7:
        actions.append("Reduce high-intensity load for the next session and review recovery status before training.")
    elif prediction.overload_probability >= 0.5:
        actions.append("Keep the player under enhanced monitoring and confirm readiness again before the next workload spike.")

    if any("sleep" in key for key in factor_keys):
        actions.append("Review sleep quantity and routine before the next field session.")
    if any(key in factor_keys for key in {"fatigue", "fatigue_rating", "acute_load", "load_ratio"}):
        actions.append("Scale volume or intensity and reassess fatigue after recovery work.")
    if any(key in factor_keys for key in {"stress", "stress_rating", "mood", "mood_rating"}):
        actions.append("Add staff follow-up on stress and mood before the next competitive block.")
    if any(key in factor_keys for key in {"doms", "doms_rating", "soreness", "muscle_soreness"}):
        actions.append("Prioritize soreness management and recovery modalities today.")

    if not actions:
        actions.append("Maintain the planned workload and continue normal daily monitoring.")

    deduped_actions: list[str] = []
    for action in actions:
        if action not in deduped_actions:
            deduped_actions.append(action)
    return deduped_actions[:4]


async def _get_organization(session: AsyncSession, organization_id: UUID) -> Organization:
    organization = await session.get(Organization, organization_id)
    if not organization:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")
    return organization


async def _get_visible_players(
    session: AsyncSession,
    current_user: User,
    *,
    team_id: UUID | None = None,
    search: str | None = None,
) -> list[tuple[Player, str | None]]:
    query = (
        select(Player, Team.name)
        .outerjoin(Team, Team.id == Player.team_id)
        .where(
            Player.organization_id == current_user.organization_id,
            Player.is_active.is_(True),
        )
        .order_by(Player.last_name, Player.first_name)
    )

    if team_id:
        query = query.where(Player.team_id == team_id)

    if search:
        search_term = f"%{search.strip().lower()}%"
        query = query.where(
            func.lower(func.concat(Player.first_name, " ", Player.last_name)).like(search_term)
        )

    if current_user.role == UserRole.PLAYER:
        if current_user.player_id is None:
            return []
        query = query.where(Player.id == current_user.player_id)

    result = await session.execute(query)
    return list(result.all())


async def _load_latest_wellness_map(
    session: AsyncSession,
    organization_id: UUID,
    player_ids: list[UUID],
) -> dict[UUID, WellnessData]:
    if not player_ids:
        return {}

    query = text(
        """
        SELECT DISTINCT ON (player_id)
            id,
            player_id,
            date,
            sleep_hours,
            fatigue_rating,
            stress_rating,
            mood_rating,
            doms_rating,
            organization_id,
            notes,
            created_at
        FROM wellness_data
        WHERE organization_id = :organization_id
          AND player_id = ANY(:player_ids)
        ORDER BY player_id, date DESC, created_at DESC
        """
    )
    result = await session.execute(
        query,
        {
            "organization_id": organization_id,
            "player_ids": player_ids,
        },
    )

    wellness_map: dict[UUID, WellnessData] = {}
    for row in result.fetchall():
        wellness_map[row.player_id] = WellnessData(
            id=row.id,
            player_id=row.player_id,
            date=row.date,
            sleep_hours=row.sleep_hours,
            fatigue_rating=row.fatigue_rating,
            stress_rating=row.stress_rating,
            mood_rating=row.mood_rating,
            doms_rating=row.doms_rating,
            organization_id=row.organization_id,
            notes=row.notes,
            created_at=row.created_at,
        )
    return wellness_map


async def _load_latest_ml_map(
    session: AsyncSession,
    organization_id: UUID,
    player_ids: list[UUID],
) -> dict[UUID, MLPrediction]:
    if not player_ids:
        return {}

    query = text(
        """
        SELECT DISTINCT ON (player_id)
            id,
            player_id,
            prediction_date,
            expected_performance,
            confidence_lower,
            confidence_upper,
            threshold,
            overload_risk_level,
            overload_probability,
            overload_confidence_lower,
            overload_confidence_upper,
            model_version,
            model_health,
            feature_importances,
            local_contributions,
            natural_language_explanation,
            organization_id,
            created_at
        FROM ml_predictions
        WHERE organization_id = :organization_id
          AND player_id = ANY(:player_ids)
        ORDER BY player_id, prediction_date DESC, created_at DESC
        """
    )
    result = await session.execute(
        query,
        {
            "organization_id": organization_id,
            "player_ids": player_ids,
        },
    )

    ml_map: dict[UUID, MLPrediction] = {}
    for row in result.fetchall():
        ml_map[row.player_id] = MLPrediction(
            id=row.id,
            player_id=row.player_id,
            prediction_date=row.prediction_date,
            expected_performance=row.expected_performance,
            confidence_lower=row.confidence_lower,
            confidence_upper=row.confidence_upper,
            threshold=row.threshold,
            overload_risk_level=row.overload_risk_level,
            overload_probability=row.overload_probability,
            overload_confidence_lower=row.overload_confidence_lower,
            overload_confidence_upper=row.overload_confidence_upper,
            model_version=row.model_version,
            model_health=row.model_health,
            feature_importances=row.feature_importances or {},
            local_contributions=row.local_contributions or {},
            natural_language_explanation=row.natural_language_explanation,
            organization_id=row.organization_id,
            created_at=row.created_at,
        )
    return ml_map


async def _load_active_alert_counts(
    session: AsyncSession,
    player_ids: list[UUID],
) -> dict[UUID, int]:
    if not player_ids:
        return {}

    query = text(
        """
        SELECT player_id, COUNT(*) AS count
        FROM player_alerts
        WHERE player_id = ANY(:player_ids)
          AND resolved = false
        GROUP BY player_id
        """
    )
    result = await session.execute(query, {"player_ids": player_ids})
    return {row.player_id: row.count for row in result.fetchall()}


async def _ensure_mobile_player_access(
    session: AsyncSession,
    current_user: User,
    player_id: UUID,
) -> tuple[Player, str | None]:
    if current_user.role == UserRole.PLAYER and current_user.player_id != player_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Players can only access their own profile")

    query = (
        select(Player, Team.name)
        .outerjoin(Team, Team.id == Player.team_id)
        .where(
            Player.id == player_id,
            Player.organization_id == current_user.organization_id,
        )
    )
    result = await session.execute(query)
    row = result.first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Player not found")
    return row


def _player_item_from_state(
    player: Player,
    team_name: str | None,
    latest_wellness: WellnessData | None,
    latest_ml: MLPrediction | None,
    active_alerts: int,
) -> MobilePlayerListItem:
    readiness_score = _compute_readiness(
        sleep_hours=latest_wellness.sleep_hours if latest_wellness else None,
        fatigue=latest_wellness.fatigue_rating if latest_wellness else None,
        stress=latest_wellness.stress_rating if latest_wellness else None,
        mood=latest_wellness.mood_rating if latest_wellness else None,
        doms=latest_wellness.doms_rating if latest_wellness else None,
    )
    readiness_source = "heuristic" if readiness_score is not None else "unknown"
    if latest_ml and readiness_score is None:
        readiness_score = round(latest_ml.expected_performance)
        readiness_source = "ml"

    overload_probability = latest_ml.overload_probability if latest_ml else None
    is_attention = (
        active_alerts > 0
        or (readiness_score is not None and readiness_score < 70)
        or (overload_probability is not None and overload_probability >= 0.55)
    )

    return MobilePlayerListItem(
        id=player.id,
        full_name=f"{player.first_name} {player.last_name}",
        role=getattr(player.role_primary, "value", str(player.role_primary)),
        jersey_number=player.jersey_number,
        team_name=team_name,
        readiness_score=readiness_score,
        readiness_source=readiness_source,
        wellness_status="attention" if is_attention else "ok",
        last_checkin_at=latest_wellness.created_at if latest_wellness else None,
        active_alerts=active_alerts,
    )


@router.post("/auth/refresh", response_model=MobileAuthResponse)
async def mobile_refresh(
    payload: MobileRefreshRequest,
    session: AsyncSession = Depends(get_session),
):
    token_payload = decode_token(payload.refresh_token)
    if token_payload.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    user_id = token_payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token missing subject")

    result = await session.execute(select(User).where(User.id == UUID(str(user_id))))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")

    if token_payload.get("auth_version", 0) != user.auth_version:
        raise HTTPException(status_code=401, detail="Session revoked")

    organization = await _get_organization(session, user.organization_id)
    return build_mobile_auth_response(user, organization)


@router.post("/auth/login", response_model=MobileAuthResponse)
async def mobile_login(
    payload: MobileLoginRequest,
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(select(User).where(User.email == payload.email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User account is inactive")

    organization = await _get_organization(session, user.organization_id)
    return build_mobile_auth_response(user, organization)


@router.get("/me", response_model=MobileMeResponse)
async def mobile_me(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    organization = await _get_organization(session, current_user.organization_id)
    return MobileMeResponse(
        user=MobileUserSummary(
            id=current_user.id,
            full_name=current_user.full_name,
            email=current_user.email,
            role=_role_name(current_user),
        ),
        organization=MobileOrganizationSummary(
            id=organization.id,
            name=organization.name,
            slug=organization.slug,
        ),
        permissions=_permission_set(current_user.role),
    )


@router.get("/dashboard", response_model=MobileDashboardResponse)
async def mobile_dashboard(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    role: str | None = Query(None),
    team_id: UUID | None = Query(None),
):
    player_rows = await _get_visible_players(session, current_user, team_id=team_id)
    players = [row[0] for row in player_rows]
    player_ids = [player.id for player in players]

    latest_wellness_map = await _load_latest_wellness_map(session, current_user.organization_id, player_ids)
    latest_ml_map = await _load_latest_ml_map(session, current_user.organization_id, player_ids)
    active_alert_counts = await _load_active_alert_counts(session, player_ids)

    player_items = [
        _player_item_from_state(
            player,
            team_name,
            latest_wellness_map.get(player.id),
            latest_ml_map.get(player.id),
            active_alert_counts.get(player.id, 0),
        )
        for player, team_name in player_rows
    ]

    total_players = len(player_items)
    completed_checkins = sum(1 for item in player_items if item.last_checkin_at and item.last_checkin_at.date() == date.today())
    checkin_pct = round((completed_checkins / total_players) * 100) if total_players else 0
    high_risk_count = sum(1 for item in player_items if item.wellness_status == "attention")

    pending_links_query = (
        select(func.count())
        .select_from(QuestionnaireLink)
        .join(Questionnaire, Questionnaire.id == QuestionnaireLink.questionnaire_id)
        .where(
            Questionnaire.organization_id == current_user.organization_id,
            Questionnaire.is_active.is_(True),
            text("(questionnaire_links.expires_at IS NULL OR questionnaire_links.expires_at >= NOW())"),
        )
    )
    pending_links_result = await session.execute(pending_links_query)
    questionnaires_pending = int(pending_links_result.scalar_one() or 0)

    highlights: list[MobileDashboardHighlight] = []
    if high_risk_count:
        highlights.append(
            MobileDashboardHighlight(
                type="alert",
                severity="high",
                title=f"{high_risk_count} players need load review",
                subtitle=f"{completed_checkins}/{total_players} check-ins completed today",
            )
        )
    else:
        highlights.append(
            MobileDashboardHighlight(
                type="status",
                severity="low",
                title="No critical wellness flags right now",
                subtitle=f"{completed_checkins}/{total_players} check-ins completed today",
            )
        )

    if questionnaires_pending:
        highlights.append(
            MobileDashboardHighlight(
                type="questionnaires",
                severity="medium",
                title=f"{questionnaires_pending} questionnaire links still open",
                subtitle="Track assignments before athlete beta rollout",
            )
        )

    return MobileDashboardResponse(
        generated_at=datetime.now(timezone.utc),
        role=role or _role_name(current_user),
        cards=MobileDashboardCards(
            players_monitored=total_players,
            checkins_completed_pct=checkin_pct,
            high_risk_players=high_risk_count,
            questionnaires_pending=questionnaires_pending,
        ),
        highlights=highlights,
        focus_players=player_items[:5],
    )


@router.get("/players", response_model=MobilePlayersResponse)
async def mobile_players(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    team_id: UUID | None = Query(None),
    search: str | None = Query(None),
    status_filter: str = Query("all", alias="status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    player_rows = await _get_visible_players(session, current_user, team_id=team_id, search=search)
    players = [row[0] for row in player_rows]
    player_ids = [player.id for player in players]

    latest_wellness_map = await _load_latest_wellness_map(session, current_user.organization_id, player_ids)
    latest_ml_map = await _load_latest_ml_map(session, current_user.organization_id, player_ids)
    active_alert_counts = await _load_active_alert_counts(session, player_ids)

    items = [
        _player_item_from_state(
            player,
            team_name,
            latest_wellness_map.get(player.id),
            latest_ml_map.get(player.id),
            active_alert_counts.get(player.id, 0),
        )
        for player, team_name in player_rows
    ]

    normalized_status = status_filter.lower()
    if normalized_status == "attention":
        items = [item for item in items if item.wellness_status == "attention"]
    elif normalized_status == "ok":
        items = [item for item in items if item.wellness_status == "ok"]

    total = len(items)
    start = (page - 1) * page_size
    end = start + page_size
    paged_items = items[start:end]

    return MobilePlayersResponse(
        items=paged_items,
        page=page,
        page_size=page_size,
        total=total,
        has_next=end < total,
    )


@router.get("/players/{player_id}", response_model=MobilePlayerDetailResponse)
async def mobile_player_detail(
    player_id: UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    player, team_name = await _ensure_mobile_player_access(session, current_user, player_id)
    latest_wellness_map = await _load_latest_wellness_map(session, current_user.organization_id, [player.id])
    latest_ml_map = await _load_latest_ml_map(session, current_user.organization_id, [player.id])
    active_alert_counts = await _load_active_alert_counts(session, [player.id])

    latest_wellness = latest_wellness_map.get(player.id)
    latest_ml = latest_ml_map.get(player.id)
    active_alerts = active_alert_counts.get(player.id, 0)
    player_item = _player_item_from_state(player, team_name, latest_wellness, latest_ml, active_alerts)

    alerts_query = text(
        """
        SELECT
            pa.id,
            pa.level,
            pa.message,
            pa.player_id,
            TRIM(COALESCE(p.first_name, '') || ' ' || COALESCE(p.last_name, '')) AS player_name,
            pa.resolved,
            pa.created_at
        FROM player_alerts
        JOIN players p ON p.id = pa.player_id
        WHERE player_id = :player_id
          AND pa.resolved = false
        ORDER BY date DESC, created_at DESC
        LIMIT 5
        """
    )
    alerts_result = await session.execute(alerts_query, {"player_id": player.id})
    alerts = [
        MobilePlayerAlert(
            id=str(row.id),
            severity=row.level,
            message=row.message,
            player_id=row.player_id,
            player_name=row.player_name,
            resolved=row.resolved,
            created_at=row.created_at,
        )
        for row in alerts_result.fetchall()
    ]

    trend_query = (
        select(WellnessData)
        .where(
            WellnessData.player_id == player.id,
            WellnessData.organization_id == current_user.organization_id,
        )
        .order_by(WellnessData.date.desc(), WellnessData.created_at.desc())
        .limit(7)
    )
    trend_rows = list((await session.execute(trend_query)).scalars().all())
    latest_trend = [
        MobilePlayerTrendPoint(
            date=entry.date,
            readiness_score=_compute_readiness(
                sleep_hours=entry.sleep_hours,
                fatigue=entry.fatigue_rating,
                stress=entry.stress_rating,
                mood=entry.mood_rating,
                doms=entry.doms_rating,
            ),
            sleep_hours=entry.sleep_hours,
            fatigue=entry.fatigue_rating,
            stress=entry.stress_rating,
        )
        for entry in reversed(trend_rows)
    ]

    return MobilePlayerDetailResponse(
        profile=MobilePlayerProfile(
            id=player.id,
            full_name=f"{player.first_name} {player.last_name}",
            role=getattr(player.role_primary, "value", str(player.role_primary)),
            date_of_birth=player.date_of_birth,
            team_name=team_name,
        ),
        snapshot=MobilePlayerSnapshot(
            readiness_score=player_item.readiness_score,
            readiness_source=player_item.readiness_source,
            wellness_status=player_item.wellness_status,
            last_checkin_at=player_item.last_checkin_at,
            ml_overload_probability=latest_ml.overload_probability if latest_ml else None,
            ml_model_version=latest_ml.model_version if latest_ml else None,
            active_alerts=player_item.active_alerts,
        ),
        alerts=alerts,
        latest_trend=latest_trend,
    )


@router.get("/players/{player_id}/trend", response_model=MobilePlayerTrendResponse)
async def mobile_player_trend(
    player_id: UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    range_value: str = Query("28d", alias="range"),
):
    player, _team_name = await _ensure_mobile_player_access(session, current_user, player_id)

    day_map = {
        "7d": 7,
        "28d": 28,
        "90d": 90,
    }
    days = day_map.get(range_value, 28)
    start_date = date.today().fromordinal(date.today().toordinal() - days + 1)

    trend_query = (
        select(WellnessData)
        .where(
            WellnessData.player_id == player.id,
            WellnessData.organization_id == current_user.organization_id,
            WellnessData.date >= start_date,
        )
        .order_by(WellnessData.date.asc(), WellnessData.created_at.asc())
    )
    trend_rows = list((await session.execute(trend_query)).scalars().all())

    series = [
        MobilePlayerTrendPoint(
            date=entry.date,
            readiness_score=_compute_readiness(
                sleep_hours=entry.sleep_hours,
                fatigue=entry.fatigue_rating,
                stress=entry.stress_rating,
                mood=entry.mood_rating,
                doms=entry.doms_rating,
            ),
            sleep_hours=entry.sleep_hours,
            fatigue=entry.fatigue_rating,
            stress=entry.stress_rating,
        )
        for entry in trend_rows
    ]

    return MobilePlayerTrendResponse(
        player_id=player.id,
        range=range_value,
        series=series,
    )


@router.get("/players/{player_id}/ml-insight", response_model=MobilePlayerMlInsightResponse)
async def mobile_player_ml_insight(
    player_id: UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    player, _team_name = await _ensure_mobile_player_access(session, current_user, player_id)

    prediction_query = (
        select(MLPrediction)
        .where(
            MLPrediction.player_id == player.id,
            MLPrediction.organization_id == current_user.organization_id,
        )
        .order_by(MLPrediction.prediction_date.desc(), MLPrediction.created_at.desc())
        .limit(1)
    )
    prediction = (await session.execute(prediction_query)).scalar_one_or_none()
    if not prediction:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No ML insight available for this player")

    factors = _build_insight_factors(prediction)
    return MobilePlayerMlInsightResponse(
        player_id=player.id,
        risk_level=getattr(prediction.overload_risk_level, "value", str(prediction.overload_risk_level)),
        overload_probability=prediction.overload_probability,
        confidence=MobilePlayerInsightConfidence(
            lower=prediction.overload_confidence_lower,
            upper=prediction.overload_confidence_upper,
        ),
        factors=factors,
        recommended_actions=_build_recommended_actions(prediction, factors),
        summary=prediction.natural_language_explanation,
        model_version=prediction.model_version,
        generated_at=prediction.prediction_date,
    )


@router.get("/alerts", response_model=MobileAlertsResponse)
async def mobile_alerts(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    scope: str = Query("team"),
):
    if current_user.role == UserRole.PLAYER:
        scope = "mine"

    conditions = ["p.organization_id = :organization_id", "pa.resolved = false"]
    params: dict[str, object] = {"organization_id": str(current_user.organization_id)}

    if scope == "mine" and current_user.player_id:
        conditions.append("pa.player_id = :player_id")
        params["player_id"] = str(current_user.player_id)

    alerts_query = text(
        f"""
        SELECT
            pa.id,
            pa.level,
            pa.message,
            pa.player_id,
            TRIM(COALESCE(p.first_name, '') || ' ' || COALESCE(p.last_name, '')) AS player_name,
            pa.resolved,
            pa.created_at
        FROM player_alerts pa
        JOIN players p ON p.id = pa.player_id
        WHERE {' AND '.join(conditions)}
        ORDER BY pa.date DESC, pa.created_at DESC
        LIMIT 30
        """
    )
    alerts_result = await session.execute(alerts_query, params)
    items = [
        MobilePlayerAlert(
            id=str(row.id),
            severity=row.level,
            message=row.message,
            player_id=row.player_id,
            player_name=row.player_name,
            resolved=row.resolved,
            created_at=row.created_at,
        )
        for row in alerts_result.fetchall()
    ]
    return MobileAlertsResponse(items=items)


@router.get("/teams", response_model=MobileTeamsResponse)
async def mobile_teams(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    teams_query = (
        select(Team, Season.name)
        .outerjoin(Season, Season.id == Team.season_id)
        .where(Team.organization_id == current_user.organization_id)
        .order_by(Team.name)
    )
    teams_result = await session.execute(teams_query)
    team_rows = list(teams_result.all())

    team_ids = [row[0].id for row in team_rows]
    player_count_query = text(
        """
        SELECT team_id, COUNT(*) AS cnt
        FROM players
        WHERE organization_id = :org_id
          AND is_active = true
          AND team_id = ANY(:team_ids)
        GROUP BY team_id
        """
    )
    pc_result = await session.execute(
        player_count_query,
        {"org_id": current_user.organization_id, "team_ids": team_ids},
    )
    player_counts: dict[UUID, int] = {row.team_id: row.cnt for row in pc_result.fetchall()}

    items = [
        MobileTeamItem(
            id=team.id,
            name=team.name,
            category=team.category,
            season_name=season_name,
            player_count=player_counts.get(team.id, 0),
        )
        for team, season_name in team_rows
    ]
    return MobileTeamsResponse(items=items, total=len(items))


@router.get("/teams/{team_id}", response_model=MobileTeamDetailResponse)
async def mobile_team_detail(
    team_id: UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    team_query = (
        select(Team, Season.name)
        .outerjoin(Season, Season.id == Team.season_id)
        .where(
            Team.id == team_id,
            Team.organization_id == current_user.organization_id,
        )
    )
    team_row = (await session.execute(team_query)).first()
    if not team_row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
    team, season_name = team_row

    player_rows = await _get_visible_players(session, current_user, team_id=team_id)
    players = [row[0] for row in player_rows]
    player_ids = [p.id for p in players]

    latest_wellness_map = await _load_latest_wellness_map(session, current_user.organization_id, player_ids)
    latest_ml_map = await _load_latest_ml_map(session, current_user.organization_id, player_ids)
    active_alert_counts = await _load_active_alert_counts(session, player_ids)

    player_items = [
        _player_item_from_state(
            player,
            team_name_val,
            latest_wellness_map.get(player.id),
            latest_ml_map.get(player.id),
            active_alert_counts.get(player.id, 0),
        )
        for player, team_name_val in player_rows
    ]

    return MobileTeamDetailResponse(
        id=team.id,
        name=team.name,
        category=team.category,
        season_name=season_name,
        players=player_items,
        player_count=len(player_items),
    )


@router.post("/checkins/wellness", response_model=MobileCheckInResponse, status_code=status.HTTP_201_CREATED)
async def mobile_checkin_wellness(
    payload: MobileCheckInRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    player_query = select(Player).where(
        Player.id == payload.player_id,
        Player.organization_id == current_user.organization_id,
        Player.is_active.is_(True),
    )
    player = (await session.execute(player_query)).scalar_one_or_none()
    if not player:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Player not found")

    if current_user.role == UserRole.PLAYER and current_user.player_id != payload.player_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Players can only submit their own check-in")

    entry = WellnessData(
        player_id=payload.player_id,
        organization_id=current_user.organization_id,
        date=payload.date.date(),
        created_at=payload.date,
        fatigue_rating=payload.fatigue,
        mood_rating=payload.mood,
        stress_rating=payload.stress,
        sleep_hours=payload.sleep_hours,
        notes=payload.notes,
    )
    session.add(entry)
    await session.commit()
    await session.refresh(entry)

    readiness_score = _compute_readiness(
        sleep_hours=entry.sleep_hours,
        fatigue=entry.fatigue_rating,
        stress=entry.stress_rating,
        mood=entry.mood_rating,
    )
    snapshot_status = "attention" if readiness_score is not None and readiness_score < 70 else "ok"

    return MobileCheckInResponse(
        success=True,
        entry_id=entry.id,
        message="Wellness check-in recorded",
        snapshot=MobileCheckInSnapshot(
            readiness_score=readiness_score,
            status=snapshot_status,
            updated_at=entry.created_at,
        ),
    )
