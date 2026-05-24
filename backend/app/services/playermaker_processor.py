"""
PlayerMaker Processor.

Processa i dati parsati dal PlayerMaker parser e li inserisce nel DB:

System A (ORM):
    - Crea/aggiorna Player (external_id = pm_player_id)
    - Crea TrainingSession (raggruppata per pm_session_id)
    - Aggiorna metriche aggregate della sessione (top_speed, distance, sprints)

System B (EAV/Analytics):
    - Crea Athlete per ogni Player
    - Salva tutte le metriche numeriche come WellnessReading con source='playermaker'
    - Crea SessionParticipation per ogni giocatore
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.player import Player, DominantFoot
from app.models.session import TrainingSession, SessionType, SessionIntensity
from app.models.player_session import PlayerSession
from app.models.sessions_wellness import (
    Athlete,
    AthleteStatus,
    Session,
    SessionType as AnalyticsSessionType,
    WellnessReading,
    SessionParticipation,
    SessionParticipationStatus,
)
from app.services.playermaker_parser import (
    PMSession,
    PMPlayerRow,
    normalize_player_name,
    map_role,
    map_dominant_foot,
)

logger = logging.getLogger(__name__)

# Mappa SessionType piattaforma → AnalyticsSessionType
_ANALYTICS_TYPE_MAP: dict[str, AnalyticsSessionType] = {
    "TRAINING":    AnalyticsSessionType.TRAINING,
    "TECHNICAL":   AnalyticsSessionType.TRAINING,
    "TACTICAL":    AnalyticsSessionType.TRAINING,
    "PHYSICAL":    AnalyticsSessionType.TRAINING,
    "GYM":         AnalyticsSessionType.TRAINING,
    "RECOVERY":    AnalyticsSessionType.RECOVERY,
    "MATCH":       AnalyticsSessionType.MATCH,
    "FRIENDLY":    AnalyticsSessionType.MATCH,
}


class PlayerMakerProcessor:
    """
    Processa una lista di PMSession e persiste i dati nel DB.

    Usa INSERT ... ON CONFLICT DO NOTHING per idempotenza:
    se il file viene ricaricato non duplica i dati.
    """

    def __init__(
        self,
        db: AsyncSession,
        organization_id: UUID,
        team_id: UUID,
    ) -> None:
        self.db = db
        self.organization_id = organization_id
        self.tenant_id = organization_id  # tenant_id == organization_id
        self.team_id = team_id

    # ── Metodi pubblici ───────────────────────────────────────────────────────

    async def process(self, sessions: list[PMSession]) -> dict:
        """
        Processa tutte le sessioni PlayerMaker.

        Returns:
            Statistiche di elaborazione
        """
        stats = {
            "sessions_created": 0,
            "sessions_updated": 0,
            "players_created": 0,
            "players_updated": 0,
            "metrics_written": 0,
            "rows_processed": 0,
            "rows_failed": 0,
        }

        for pm_session in sessions:
            try:
                ts, created = await self._upsert_training_session(pm_session)
                if created:
                    stats["sessions_created"] += 1
                else:
                    stats["sessions_updated"] += 1

                analytics_session = await self._upsert_analytics_session(pm_session, ts)

                for pm_player in pm_session.players:
                    try:
                        player, p_created = await self._upsert_player(pm_player)
                        if p_created:
                            stats["players_created"] += 1
                        else:
                            stats["players_updated"] += 1

                        athlete = await self._ensure_athlete(player)
                        await self._upsert_session_participation(
                            analytics_session, athlete, pm_player
                        )

                        n_metrics = await self._write_metrics(
                            athlete, pm_player, pm_session.session_date
                        )
                        stats["metrics_written"] += n_metrics
                        stats["rows_processed"] += 1

                    except Exception as player_err:
                        logger.warning(
                            f"Errore processando giocatore {pm_player.pm_player_id} "
                            f"sessione {pm_session.pm_session_id}: {player_err}"
                        )
                        stats["rows_failed"] += 1

                # Aggiorna metriche aggregate della sessione (top_speed, distanza, ecc.)
                await self._update_session_aggregates(ts, pm_session)
                await self.db.flush()

            except Exception as session_err:
                logger.error(
                    f"Errore sessione {pm_session.pm_session_id}: {session_err}"
                )
                stats["rows_failed"] += len(pm_session.players)

        return stats

    # ── Sessioni ──────────────────────────────────────────────────────────────

    async def _upsert_training_session(
        self, pm: PMSession
    ) -> tuple[TrainingSession, bool]:
        """Crea o recupera una TrainingSession per questa sessione PlayerMaker."""
        # Cerca per external_id basato su pm_session_id
        external_id = f"pm_{pm.pm_session_id}"
        stmt = select(TrainingSession).where(
            TrainingSession.organization_id == self.organization_id,
            TrainingSession.focus_area == external_id,  # usiamo focus_area come external_id
        )
        result = await self.db.execute(stmt)
        ts = result.scalar_one_or_none()

        session_type_str = pm.session_type
        try:
            session_type = SessionType(session_type_str)
        except ValueError:
            session_type = SessionType.TRAINING

        intensity_str = pm.intensity
        try:
            intensity = SessionIntensity(intensity_str) if intensity_str else SessionIntensity.MEDIUM
        except ValueError:
            intensity = SessionIntensity.MEDIUM

        if ts:
            return ts, False

        ts = TrainingSession(
            session_date=pm.session_date,
            session_type=session_type,
            duration_min=pm.duration_min or 90,
            team_id=self.team_id,
            focus=pm.phase_type or None,
            focus_area=external_id,   # salviamo pm_session_id qui per deduplication
            description=f"PlayerMaker import - {pm.season}",
            coach_notes=f"Tag: {pm.tag}" if pm.tag and pm.tag != "N/A" else None,
            intensity=intensity,
            organization_id=self.organization_id,
        )
        self.db.add(ts)
        await self.db.flush()
        logger.debug(f"Creata TrainingSession pm_{pm.pm_session_id}")
        return ts, True

    async def _upsert_analytics_session(
        self, pm: PMSession, ts: TrainingSession
    ) -> Session:
        """Crea o recupera la Session nel sistema Analytics (System B)."""
        stmt = select(Session).where(
            Session.tenant_id == self.tenant_id,
            Session.team_id == self.team_id,
            Session.start_ts == pm.session_date,
        )
        result = await self.db.execute(stmt)
        session = result.scalar_one_or_none()

        analytics_type = _ANALYTICS_TYPE_MAP.get(pm.session_type, AnalyticsSessionType.TRAINING)

        if session:
            return session

        from datetime import timedelta
        end_ts = pm.session_date + timedelta(minutes=pm.duration_min or 90)

        session = Session(
            tenant_id=self.tenant_id,
            team_id=self.team_id,
            type=analytics_type,
            start_ts=pm.session_date,
            end_ts=end_ts,
            notes=f"PlayerMaker {pm.season} - {pm.phase_type}",
        )
        self.db.add(session)
        await self.db.flush()
        return session

    async def _update_session_aggregates(
        self, ts: TrainingSession, pm: PMSession
    ) -> None:
        """
        Aggiorna le metriche aggregate di una TrainingSession
        calcolando il massimo/media tra tutti i giocatori.
        """
        if not pm.players:
            return

        top_speeds = [p.top_speed_ms for p in pm.players if p.top_speed_ms is not None]
        distances = [p.distance_m for p in pm.players if p.distance_m is not None]
        sprints = [p.sprints_count for p in pm.players if p.sprints_count is not None]

        if top_speeds and ts.top_speed_ms is None:
            ts.top_speed_ms = max(top_speeds)
        if distances and ts.distance_m is None:
            ts.distance_m = sum(distances) / len(distances)  # media team
        if sprints and ts.sprints_count is None:
            ts.sprints_count = int(sum(sprints) / len(sprints))  # media team

        await self.db.flush()

    # ── Giocatori ─────────────────────────────────────────────────────────────

    async def _upsert_player(self, pm_player: PMPlayerRow) -> tuple[Player, bool]:
        """
        Crea o aggiorna un Player usando pm_player_id come external_id.
        """
        external_id = f"pm_{pm_player.pm_player_id}"

        stmt = select(Player).where(Player.external_id == external_id)
        result = await self.db.execute(stmt)
        player = result.scalar_one_or_none()

        first_name, last_name = normalize_player_name(pm_player.player_name)
        role = map_role(pm_player.position_category)
        foot = map_dominant_foot(pm_player.dominant_leg)

        if player:
            # Aggiorna solo se i valori fisici sono cambiati (più recenti)
            updated = False
            if pm_player.height_cm and pm_player.height_cm > 0 and player.height_cm != pm_player.height_cm:
                player.height_cm = pm_player.height_cm
                updated = True
            if pm_player.weight_kg and pm_player.weight_kg > 0 and player.weight_kg != pm_player.weight_kg:
                player.weight_kg = pm_player.weight_kg
                updated = True
            if updated:
                await self.db.flush()
            return player, False

        # Crea nuovo player
        # La data di nascita in PlayerMaker spesso è N/A nei file aggregati
        # Usiamo l'anno di nascita come fallback
        dob = pm_player.date_of_birth
        if dob is None and pm_player.year_of_birth:
            from datetime import date
            dob = date(pm_player.year_of_birth, 1, 1)

        player = Player(
            external_id=external_id,
            first_name=first_name,
            last_name=last_name,
            date_of_birth=dob or datetime(2000, 1, 1).date(),
            nationality="IT",
            role_primary=role,
            dominant_foot=DominantFoot(foot),
            height_cm=pm_player.height_cm if pm_player.height_cm and pm_player.height_cm > 0 else None,
            weight_kg=pm_player.weight_kg if pm_player.weight_kg and pm_player.weight_kg > 0 else None,
            organization_id=self.organization_id,
            team_id=self.team_id,
            is_active=True,
            consent_given=False,  # GDPR: richiede conferma manuale
        )
        self.db.add(player)
        await self.db.flush()
        logger.debug(f"Creato Player {external_id}: {first_name} {last_name}")
        return player, True

    # ── Athlete sync ──────────────────────────────────────────────────────────

    async def _ensure_athlete(self, player: Player) -> Athlete:
        """Crea o recupera l'Athlete corrispondente al Player (System B)."""
        stmt = select(Athlete).where(
            Athlete.tenant_id == self.tenant_id,
            Athlete.player_id == player.id,
        )
        result = await self.db.execute(stmt)
        athlete = result.scalar_one_or_none()

        if athlete:
            return athlete

        athlete = Athlete(
            tenant_id=self.tenant_id,
            player_id=player.id,
            pii_token=f"pii_{player.id}",
            status=AthleteStatus.ACTIVE,
        )
        self.db.add(athlete)
        await self.db.flush()
        return athlete

    # ── Partecipazione sessione ───────────────────────────────────────────────

    async def _upsert_session_participation(
        self,
        session: Session,
        athlete: Athlete,
        pm_player: PMPlayerRow,
    ) -> SessionParticipation:
        """Registra la partecipazione del giocatore alla sessione."""
        stmt = select(SessionParticipation).where(
            SessionParticipation.tenant_id == self.tenant_id,
            SessionParticipation.session_id == session.session_id,
            SessionParticipation.athlete_id == athlete.athlete_id,
        )
        result = await self.db.execute(stmt)
        participation = result.scalar_one_or_none()

        if participation:
            return participation

        participation = SessionParticipation(
            tenant_id=self.tenant_id,
            session_id=session.session_id,
            athlete_id=athlete.athlete_id,
            status=SessionParticipationStatus.COMPLETED,
        )
        self.db.add(participation)
        await self.db.flush()
        return participation

    # ── Metriche EAV ─────────────────────────────────────────────────────────

    async def _write_metrics(
        self,
        athlete: Athlete,
        pm_player: PMPlayerRow,
        event_ts: datetime,
    ) -> int:
        """
        Scrive le metriche PlayerMaker come WellnessReading nel sistema EAV.

        Evita duplicati: controlla se esiste già una lettura per
        (athlete_id, metric, event_ts, source='playermaker').

        Returns:
            Numero di metriche scritte
        """
        if not pm_player.metrics:
            return 0

        # Controlla metriche già presenti (per idempotenza)
        from sqlalchemy import and_
        stmt = select(WellnessReading.metric).where(
            and_(
                WellnessReading.athlete_id == athlete.athlete_id,
                WellnessReading.source == "playermaker",
                WellnessReading.event_ts == event_ts,
            )
        )
        result = await self.db.execute(stmt)
        existing_metrics = {row[0] for row in result.fetchall()}

        written = 0
        for metric_key, value in pm_player.metrics.items():
            if metric_key in existing_metrics:
                continue
            reading = WellnessReading(
                tenant_id=self.tenant_id,
                athlete_id=athlete.athlete_id,
                source="playermaker",
                metric=metric_key,
                value=value,
                unit=None,  # l'unità è definita nel MetricCatalog
                event_ts=event_ts,
                quality_score=0.95,  # alta qualità - sensore PlayerMaker
            )
            self.db.add(reading)
            written += 1

        # Scrivi anche metriche dirette (top_speed, distance, sprints) per completezza
        direct_metrics: dict[str, Optional[float]] = {
            "pm_top_speed_ms": pm_player.top_speed_ms,
            "pm_distance_m":   pm_player.distance_m,
            "pm_participation_min": pm_player.participation_min,
        }
        for metric_key, value in direct_metrics.items():
            if value is not None and metric_key not in existing_metrics:
                reading = WellnessReading(
                    tenant_id=self.tenant_id,
                    athlete_id=athlete.athlete_id,
                    source="playermaker",
                    metric=metric_key,
                    value=value,
                    unit=None,
                    event_ts=event_ts,
                    quality_score=0.95,
                )
                self.db.add(reading)
                written += 1

        if written > 0:
            await self.db.flush()

        return written
