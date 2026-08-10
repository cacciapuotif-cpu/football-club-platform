"""
Sync Service - Bidirectional synchronization between System A and System B.

System A (Primary Operations):
- Player, TrainingSession, WellnessData
- Uses organization_id for multi-tenancy

System B (ML & Analytics):
- Athlete, Session, WellnessReading, Feature
- Uses tenant_id for multi-tenancy
- Privacy layer with PII tokens
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from app.models.player import Player
from app.models.session import SessionType as TrainingSessionType
from app.models.session import TrainingSession
from app.models.sessions_wellness import (
    Athlete,
    AthleteStatus,
    Session,
    SessionParticipation,
    SessionParticipationStatus,
    WellnessReading,
)
from app.models.sessions_wellness import (
    SessionType as AnalyticsSessionType,
)
from app.models.wellness import WellnessData
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


class SyncService:
    """Service for synchronizing data between System A and System B."""

    @staticmethod
    async def sync_player_to_athlete(
        db: AsyncSession,
        player: Player,
        tenant_id: UUID,
        pii_token: Optional[str] = None,
    ) -> Athlete:
        """
        Sync a Player (System A) to an Athlete (System B).

        Creates or updates the corresponding Athlete record.

        Args:
            db: Database session
            player: Player object from System A
            tenant_id: Tenant/organization UUID
            pii_token: Optional PII token for privacy layer

        Returns:
            Athlete object (created or existing)
        """
        # Check if athlete already exists
        stmt = select(Athlete).where(
            Athlete.tenant_id == tenant_id,
            Athlete.player_id == player.id
        )
        result = await db.execute(stmt)
        athlete = result.scalar_one_or_none()

        desired_status = (
            AthleteStatus.ACTIVE if player.is_active else AthleteStatus.INACTIVE
        )
        if athlete:
            # Update existing athlete
            athlete.status = desired_status
            if pii_token:
                athlete.pii_token = pii_token
        else:
            # Create new athlete
            athlete = Athlete(
                tenant_id=tenant_id,
                player_id=player.id,
                pii_token=pii_token or f"pii_{player.id}",
                status=desired_status,
            )
            db.add(athlete)

        await db.flush()
        return athlete

    @staticmethod
    async def get_or_create_athlete_for_player(
        db: AsyncSession,
        player_id: UUID,
        tenant_id: UUID,
    ) -> Optional[Athlete]:
        """
        Get existing athlete for a player or return None.

        Args:
            db: Database session
            player_id: Player UUID
            tenant_id: Tenant UUID

        Returns:
            Athlete object or None if not found
        """
        stmt = select(Athlete).where(
            Athlete.tenant_id == tenant_id,
            Athlete.player_id == player_id
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def sync_wellness_data_to_readings(
        db: AsyncSession,
        wellness_data: WellnessData,
        tenant_id: UUID,
    ) -> list[WellnessReading]:
        """
        Sync WellnessData (System A structured) to WellnessReading (System B EAV).

        Converts structured wellness fields into EAV (Entity-Attribute-Value) readings.

        Args:
            db: Database session
            wellness_data: WellnessData object from System A
            tenant_id: Tenant UUID

        Returns:
            List of created WellnessReading objects
        """
        # Get or create athlete for this player
        athlete = await SyncService.get_or_create_athlete_for_player(
            db, wellness_data.player_id, tenant_id
        )

        if not athlete:
            # Auto-create athlete if it doesn't exist
            stmt = select(Player).where(Player.id == wellness_data.player_id)
            result = await db.execute(stmt)
            player = result.scalar_one_or_none()

            if player:
                athlete = await SyncService.sync_player_to_athlete(db, player, tenant_id)
            else:
                return []

        readings = []
        event_ts = datetime.combine(wellness_data.date, datetime.min.time())

        # Mapping of WellnessData fields to WellnessReading metrics
        field_mapping = {
            "sleep_hours": ("sleep", "hours"),
            "sleep_quality": ("sleep_quality", "rating"),
            "hrv_ms": ("hrv", "ms"),
            "resting_hr_bpm": ("resting_hr", "bpm"),
            "doms_rating": ("doms", "rating"),
            "fatigue_rating": ("fatigue", "rating"),
            "stress_rating": ("stress", "rating"),
            "mood_rating": ("mood", "rating"),
            "motivation_rating": ("motivation", "rating"),
            "hydration_rating": ("hydration", "rating"),
            "hydration_pct": ("hydration_pct", "percent"),
            "body_weight_kg": ("body_weight", "kg"),
            "srpe": ("srpe", "rating"),
            "session_duration_min": ("session_duration", "minutes"),
            "training_load": ("training_load", "au"),  # arbitrary units
        }

        for field_name, (metric, unit) in field_mapping.items():
            value = getattr(wellness_data, field_name, None)

            if value is not None:
                reading = WellnessReading(
                    tenant_id=tenant_id,
                    athlete_id=athlete.athlete_id,
                    source="wellness_sync",
                    metric=metric,
                    value=float(value),
                    unit=unit,
                    event_ts=event_ts,
                    quality_score=1.0,  # High quality - from structured data
                )
                db.add(reading)
                readings.append(reading)

        await db.flush()
        return readings

    @staticmethod
    def _map_session_type(training_type: TrainingSessionType) -> AnalyticsSessionType:
        """
        Map TrainingSessionType (System A) to SessionType (System B).

        Args:
            training_type: Session type from System A

        Returns:
            Corresponding session type for System B
        """
        mapping = {
            TrainingSessionType.TRAINING: AnalyticsSessionType.TRAINING,
            TrainingSessionType.TECHNICAL: AnalyticsSessionType.TRAINING,
            TrainingSessionType.TACTICAL: AnalyticsSessionType.TRAINING,
            TrainingSessionType.PHYSICAL: AnalyticsSessionType.TRAINING,
            TrainingSessionType.PSYCHOLOGICAL: AnalyticsSessionType.TRAINING,
            TrainingSessionType.FRIENDLY: AnalyticsSessionType.MATCH,
            TrainingSessionType.RECOVERY: AnalyticsSessionType.RECOVERY,
            TrainingSessionType.GYM: AnalyticsSessionType.TRAINING,
        }
        return mapping.get(training_type, AnalyticsSessionType.OTHER)

    @staticmethod
    async def sync_training_session_to_session(
        db: AsyncSession,
        training_session: TrainingSession,
        tenant_id: UUID,
    ) -> Session:
        """
        Sync TrainingSession (System A) to Session (System B).

        Args:
            db: Database session
            training_session: TrainingSession object from System A
            tenant_id: Tenant UUID

        Returns:
            Session object (created or updated)
        """
        # Check if session already exists (use external_id pattern if needed)
        # For now, we'll check by matching session_date and team_id
        stmt = select(Session).where(
            Session.tenant_id == tenant_id,
            Session.team_id == training_session.team_id,
            Session.start_ts == training_session.session_date
        )
        result = await db.execute(stmt)
        session = result.scalar_one_or_none()

        # Calculate end time
        end_ts = None
        if training_session.duration_min:
            from datetime import timedelta
            end_ts = training_session.session_date + timedelta(minutes=training_session.duration_min)

        # Map session type
        session_type = SyncService._map_session_type(training_session.session_type)

        if session:
            # Update existing session
            session.type = session_type
            session.end_ts = end_ts
            session.rpe_avg = training_session.actual_intensity_avg
            session.load = training_session.actual_intensity_avg  # Could be improved
            session.notes = training_session.coach_notes
        else:
            # Create new session
            session = Session(
                tenant_id=tenant_id,
                team_id=training_session.team_id,
                type=session_type,
                start_ts=training_session.session_date,
                end_ts=end_ts,
                rpe_avg=training_session.actual_intensity_avg,
                load=training_session.actual_intensity_avg,
                notes=training_session.coach_notes,
            )
            db.add(session)

        await db.flush()
        return session

    @staticmethod
    async def ensure_player_athlete_sync(
        db: AsyncSession,
        player_id: UUID,
        organization_id: UUID,
    ) -> Athlete:
        """
        Ensure a player has a corresponding athlete.

        This is a convenience method that:
        1. Fetches the player
        2. Creates/updates the athlete
        3. Returns the athlete

        Args:
            db: Database session
            player_id: Player UUID
            organization_id: Organization UUID (used as tenant_id)

        Returns:
            Athlete object

        Raises:
            ValueError: If player not found
        """
        stmt = select(Player).where(Player.id == player_id)
        result = await db.execute(stmt)
        player = result.scalar_one_or_none()

        if not player:
            raise ValueError(f"Player {player_id} not found")

        return await SyncService.sync_player_to_athlete(
            db=db,
            player=player,
            tenant_id=organization_id,
        )

    @staticmethod
    async def bulk_sync_players_to_athletes(
        db: AsyncSession,
        organization_id: UUID,
    ) -> int:
        """
        Sync all players in an organization to athletes.

        Useful for initial setup or batch synchronization.

        Args:
            db: Database session
            organization_id: Organization UUID (used as tenant_id)

        Returns:
            Number of athletes created/updated
        """
        # Get all players (we'd need to add organization filtering to Player model)
        # For now, this is a placeholder implementation
        stmt = select(Player)
        result = await db.execute(stmt)
        players = result.scalars().all()

        count = 0
        for player in players:
            await SyncService.sync_player_to_athlete(
                db=db,
                player=player,
                tenant_id=organization_id,
            )
            count += 1

        await db.flush()
        return count

    @staticmethod
    async def sync_session_participation(
        db: AsyncSession,
        session: Session,
        athlete_id: UUID,
        rpe: Optional[float] = None,
        load: Optional[float] = None,
        status: SessionParticipationStatus = SessionParticipationStatus.COMPLETED,
    ) -> SessionParticipation:
        """
        Create or update session participation record.

        Args:
            db: Database session
            session: Session object
            athlete_id: Athlete UUID
            rpe: Rating of Perceived Exertion
            load: Training load
            status: Participation status

        Returns:
            SessionParticipation object
        """
        # Check if participation already exists
        stmt = select(SessionParticipation).where(
            SessionParticipation.tenant_id == session.tenant_id,
            SessionParticipation.session_id == session.session_id,
            SessionParticipation.athlete_id == athlete_id,
        )
        result = await db.execute(stmt)
        participation = result.scalar_one_or_none()

        if participation:
            # Update existing
            participation.rpe = rpe
            participation.load = load
            participation.status = status
        else:
            # Create new
            participation = SessionParticipation(
                tenant_id=session.tenant_id,
                session_id=session.session_id,
                athlete_id=athlete_id,
                rpe=rpe,
                load=load,
                status=status,
            )
            db.add(participation)

        await db.flush()
        return participation


# Convenience functions for easy import
async def sync_player_to_athlete(
    db: AsyncSession,
    player: Player,
    tenant_id: UUID,
    pii_token: Optional[str] = None,
) -> Athlete:
    """Convenience wrapper for SyncService.sync_player_to_athlete."""
    return await SyncService.sync_player_to_athlete(db, player, tenant_id, pii_token)


async def sync_wellness_data_to_readings(
    db: AsyncSession,
    wellness_data: WellnessData,
    tenant_id: UUID,
) -> list[WellnessReading]:
    """Convenience wrapper for SyncService.sync_wellness_data_to_readings."""
    return await SyncService.sync_wellness_data_to_readings(db, wellness_data, tenant_id)


async def sync_training_session_to_session(
    db: AsyncSession,
    training_session: TrainingSession,
    tenant_id: UUID,
) -> Session:
    """Convenience wrapper for SyncService.sync_training_session_to_session."""
    return await SyncService.sync_training_session_to_session(db, training_session, tenant_id)
