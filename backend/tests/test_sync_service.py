"""
Tests for sync_service - System A ↔ System B synchronization.

Tests verify that:
1. Player → Athlete sync works correctly
2. WellnessData → WellnessReading sync works correctly
3. TrainingSession → Session sync works correctly
4. Sync functions are idempotent (can be called multiple times)
5. Sync handles edge cases gracefully
"""

from datetime import date, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models.player import Player, PlayerRole, DominantFoot
from app.models.session import TrainingSession, SessionType as TrainingSessionType, SessionIntensity
from app.models.wellness import WellnessData
from app.models.sessions_wellness import (
    Athlete,
    AthleteStatus,
    Session,
    SessionType as AnalyticsSessionType,
    WellnessReading,
)
from app.services.sync_service import (
    SyncService,
    sync_player_to_athlete,
    sync_wellness_data_to_readings,
    sync_training_session_to_session,
)


# ============================================
# FIXTURES
# ============================================


@pytest.fixture
async def db_session():
    """Get database session for testing."""
    async for session in get_session():
        yield session
        await session.rollback()  # Rollback after each test
        await session.close()


@pytest.fixture
def tenant_id():
    """Test tenant ID."""
    return uuid4()


@pytest.fixture
def test_player_data():
    """Test player data."""
    return {
        "first_name": "Test",
        "last_name": "Player",
        "date_of_birth": date(1995, 5, 15),
        "role_primary": PlayerRole.MF,
        "dominant_foot": DominantFoot.RIGHT,
        "nationality": "IT",
    }


@pytest.fixture
async def test_player(db_session: AsyncSession, tenant_id, test_player_data):
    """Create a test player in the database."""
    player = Player(
        **test_player_data,
        organization_id=tenant_id,
    )
    db_session.add(player)
    await db_session.flush()
    return player


@pytest.fixture
async def test_wellness_data(db_session: AsyncSession, test_player: Player):
    """Create test wellness data."""
    wellness = WellnessData(
        player_id=test_player.id,
        organization_id=test_player.organization_id,
        date=date.today(),
        sleep_hours=7.5,
        sleep_quality=4,
        fatigue_rating=2,
        stress_rating=3,
        mood_rating=4,
        motivation_rating=5,
        hydration_rating=4,
        resting_hr_bpm=60,
        hrv_ms=65.0,
        body_weight_kg=75.5,
    )
    db_session.add(wellness)
    await db_session.flush()
    return wellness


@pytest.fixture
async def test_training_session(db_session: AsyncSession, tenant_id):
    """Create test training session."""
    team_id = uuid4()  # Mock team
    session = TrainingSession(
        session_date=datetime.utcnow(),
        duration_min=90,
        team_id=team_id,
        organization_id=tenant_id,
        session_type=TrainingSessionType.TRAINING,
        intensity=SessionIntensity.HIGH,
        actual_intensity_avg=7.5,
        coach_notes="Great training session",
    )
    db_session.add(session)
    await db_session.flush()
    return session


# ============================================
# PLAYER → ATHLETE SYNC TESTS
# ============================================


@pytest.mark.asyncio
async def test_sync_player_to_athlete_create(db_session: AsyncSession, test_player: Player, tenant_id):
    """Test creating a new athlete from a player."""
    # Execute sync
    athlete = await sync_player_to_athlete(
        db=db_session,
        player=test_player,
        tenant_id=tenant_id,
    )

    # Verify athlete was created
    assert athlete is not None
    assert athlete.player_id == test_player.id
    assert athlete.tenant_id == tenant_id
    assert athlete.status == AthleteStatus.ACTIVE
    assert athlete.pii_token is not None

    # Verify it's in the database
    stmt = select(Athlete).where(Athlete.athlete_id == athlete.athlete_id)
    result = await db_session.execute(stmt)
    db_athlete = result.scalar_one_or_none()
    assert db_athlete is not None
    assert db_athlete.player_id == test_player.id


@pytest.mark.asyncio
async def test_sync_player_to_athlete_update(db_session: AsyncSession, test_player: Player, tenant_id):
    """Test updating an existing athlete."""
    # Create athlete first
    athlete1 = await sync_player_to_athlete(
        db=db_session,
        player=test_player,
        tenant_id=tenant_id,
        pii_token="original_token",
    )
    await db_session.flush()

    # Sync again with new PII token
    athlete2 = await sync_player_to_athlete(
        db=db_session,
        player=test_player,
        tenant_id=tenant_id,
        pii_token="updated_token",
    )

    # Should return the same athlete (updated)
    assert athlete2.athlete_id == athlete1.athlete_id
    assert athlete2.pii_token == "updated_token"

    # Verify only one athlete exists
    stmt = select(Athlete).where(
        Athlete.tenant_id == tenant_id,
        Athlete.player_id == test_player.id
    )
    result = await db_session.execute(stmt)
    athletes = result.scalars().all()
    assert len(athletes) == 1


@pytest.mark.asyncio
async def test_sync_player_to_athlete_idempotent(db_session: AsyncSession, test_player: Player, tenant_id):
    """Test that syncing the same player multiple times is idempotent."""
    # Sync 3 times
    athlete1 = await sync_player_to_athlete(db_session, test_player, tenant_id)
    athlete2 = await sync_player_to_athlete(db_session, test_player, tenant_id)
    athlete3 = await sync_player_to_athlete(db_session, test_player, tenant_id)

    # All should return the same athlete
    assert athlete1.athlete_id == athlete2.athlete_id == athlete3.athlete_id

    # Verify only one athlete exists
    stmt = select(Athlete).where(Athlete.tenant_id == tenant_id)
    result = await db_session.execute(stmt)
    athletes = result.scalars().all()
    assert len(athletes) == 1


# ============================================
# WELLNESS DATA → READINGS SYNC TESTS
# ============================================


@pytest.mark.asyncio
async def test_sync_wellness_data_to_readings(
    db_session: AsyncSession,
    test_player: Player,
    test_wellness_data: WellnessData,
    tenant_id,
):
    """Test syncing wellness data to readings."""
    # First ensure athlete exists
    await sync_player_to_athlete(db_session, test_player, tenant_id)

    # Execute sync
    readings = await sync_wellness_data_to_readings(
        db=db_session,
        wellness_data=test_wellness_data,
        tenant_id=tenant_id,
    )

    # Verify readings were created
    assert len(readings) > 0

    # Check specific metrics
    metric_names = {r.metric for r in readings}
    expected_metrics = {
        "sleep", "sleep_quality", "fatigue", "stress", "mood",
        "motivation", "hydration", "resting_hr", "hrv", "body_weight"
    }
    assert expected_metrics.issubset(metric_names)

    # Verify values
    sleep_reading = next(r for r in readings if r.metric == "sleep")
    assert sleep_reading.value == 7.5
    assert sleep_reading.unit == "hours"
    assert sleep_reading.source == "wellness_sync"
    assert sleep_reading.quality_score == 1.0


@pytest.mark.asyncio
async def test_sync_wellness_auto_creates_athlete(
    db_session: AsyncSession,
    test_player: Player,
    test_wellness_data: WellnessData,
    tenant_id,
):
    """Test that wellness sync auto-creates athlete if it doesn't exist."""
    # Verify no athlete exists yet
    stmt = select(Athlete).where(
        Athlete.tenant_id == tenant_id,
        Athlete.player_id == test_player.id
    )
    result = await db_session.execute(stmt)
    assert result.scalar_one_or_none() is None

    # Execute sync (should auto-create athlete)
    readings = await sync_wellness_data_to_readings(
        db=db_session,
        wellness_data=test_wellness_data,
        tenant_id=tenant_id,
    )

    # Verify athlete was created
    result = await db_session.execute(stmt)
    athlete = result.scalar_one_or_none()
    assert athlete is not None
    assert athlete.player_id == test_player.id

    # Verify readings were created
    assert len(readings) > 0


@pytest.mark.asyncio
async def test_sync_wellness_partial_data(db_session: AsyncSession, test_player: Player, tenant_id):
    """Test syncing wellness data with only some fields populated."""
    # Create wellness with only a few fields
    wellness = WellnessData(
        player_id=test_player.id,
        organization_id=tenant_id,
        date=date.today(),
        fatigue_rating=3,
        mood_rating=4,
        # Other fields are None
    )
    db_session.add(wellness)
    await db_session.flush()

    # Ensure athlete exists
    await sync_player_to_athlete(db_session, test_player, tenant_id)

    # Execute sync
    readings = await sync_wellness_data_to_readings(
        db=db_session,
        wellness_data=wellness,
        tenant_id=tenant_id,
    )

    # Should only create readings for populated fields
    assert len(readings) == 2  # fatigue and mood
    metric_names = {r.metric for r in readings}
    assert metric_names == {"fatigue", "mood"}


# ============================================
# TRAINING SESSION → SESSION SYNC TESTS
# ============================================


@pytest.mark.asyncio
async def test_sync_training_session_to_session(
    db_session: AsyncSession,
    test_training_session: TrainingSession,
    tenant_id,
):
    """Test syncing training session to analytics session."""
    # Execute sync
    session = await sync_training_session_to_session(
        db=db_session,
        training_session=test_training_session,
        tenant_id=tenant_id,
    )

    # Verify session was created
    assert session is not None
    assert session.tenant_id == tenant_id
    assert session.team_id == test_training_session.team_id
    assert session.type == AnalyticsSessionType.TRAINING
    assert session.start_ts == test_training_session.session_date

    # Verify end time calculation
    expected_end = test_training_session.session_date + timedelta(minutes=90)
    assert session.end_ts == expected_end

    # Verify RPE and load
    assert session.rpe_avg == test_training_session.actual_intensity_avg
    assert session.notes == test_training_session.coach_notes


@pytest.mark.asyncio
async def test_sync_training_session_type_mapping(
    db_session: AsyncSession,
    tenant_id,
):
    """Test that training session types are correctly mapped."""
    team_id = uuid4()

    # Test different session types
    type_mappings = [
        (TrainingSessionType.TRAINING, AnalyticsSessionType.TRAINING),
        (TrainingSessionType.FRIENDLY, AnalyticsSessionType.MATCH),
        (TrainingSessionType.RECOVERY, AnalyticsSessionType.RECOVERY),
        (TrainingSessionType.GYM, AnalyticsSessionType.TRAINING),
    ]

    for training_type, expected_analytics_type in type_mappings:
        training_session = TrainingSession(
            session_date=datetime.utcnow(),
            duration_min=60,
            team_id=team_id,
            organization_id=tenant_id,
            session_type=training_type,
        )
        db_session.add(training_session)
        await db_session.flush()

        session = await sync_training_session_to_session(
            db=db_session,
            training_session=training_session,
            tenant_id=tenant_id,
        )

        assert session.type == expected_analytics_type


@pytest.mark.asyncio
async def test_sync_training_session_idempotent(
    db_session: AsyncSession,
    test_training_session: TrainingSession,
    tenant_id,
):
    """Test that syncing the same session multiple times is idempotent."""
    # Sync twice
    session1 = await sync_training_session_to_session(
        db=db_session,
        training_session=test_training_session,
        tenant_id=tenant_id,
    )
    session2 = await sync_training_session_to_session(
        db=db_session,
        training_session=test_training_session,
        tenant_id=tenant_id,
    )

    # Should return the same session
    assert session1.session_id == session2.session_id

    # Verify only one session exists
    stmt = select(Session).where(
        Session.tenant_id == tenant_id,
        Session.team_id == test_training_session.team_id,
        Session.start_ts == test_training_session.session_date
    )
    result = await db_session.execute(stmt)
    sessions = result.scalars().all()
    assert len(sessions) == 1


# ============================================
# EDGE CASES & ERROR HANDLING
# ============================================


@pytest.mark.asyncio
async def test_get_or_create_athlete_for_nonexistent_player(db_session: AsyncSession, tenant_id):
    """Test getting athlete for a player that doesn't exist."""
    fake_player_id = uuid4()

    athlete = await SyncService.get_or_create_athlete_for_player(
        db=db_session,
        player_id=fake_player_id,
        tenant_id=tenant_id,
    )

    # Should return None
    assert athlete is None


@pytest.mark.asyncio
async def test_ensure_player_athlete_sync_missing_player(db_session: AsyncSession, tenant_id):
    """Test ensure_player_athlete_sync with non-existent player raises error."""
    fake_player_id = uuid4()

    with pytest.raises(ValueError, match="Player .* not found"):
        await SyncService.ensure_player_athlete_sync(
            db=db_session,
            player_id=fake_player_id,
            organization_id=tenant_id,
        )


@pytest.mark.asyncio
async def test_sync_wellness_with_all_none_values(
    db_session: AsyncSession,
    test_player: Player,
    tenant_id,
):
    """Test syncing wellness data with all optional fields as None."""
    wellness = WellnessData(
        player_id=test_player.id,
        organization_id=tenant_id,
        date=date.today(),
        # All wellness fields are None
    )
    db_session.add(wellness)
    await db_session.flush()

    # Ensure athlete exists
    await sync_player_to_athlete(db_session, test_player, tenant_id)

    # Execute sync
    readings = await sync_wellness_data_to_readings(
        db=db_session,
        wellness_data=wellness,
        tenant_id=tenant_id,
    )

    # Should return empty list (no readings to create)
    assert len(readings) == 0


# ============================================
# INTEGRATION TESTS
# ============================================


@pytest.mark.asyncio
async def test_full_sync_workflow(db_session: AsyncSession, tenant_id, test_player_data):
    """Test complete sync workflow: Player → Athlete → Wellness → Readings."""
    # 1. Create player
    player = Player(**test_player_data, organization_id=tenant_id)
    db_session.add(player)
    await db_session.flush()

    # 2. Sync player to athlete
    athlete = await sync_player_to_athlete(db_session, player, tenant_id)
    assert athlete.player_id == player.id

    # 3. Create wellness data
    wellness = WellnessData(
        player_id=player.id,
        organization_id=tenant_id,
        date=date.today(),
        fatigue_rating=3,
        mood_rating=4,
        sleep_hours=8.0,
    )
    db_session.add(wellness)
    await db_session.flush()

    # 4. Sync wellness to readings
    readings = await sync_wellness_data_to_readings(
        db=db_session,
        wellness_data=wellness,
        tenant_id=tenant_id,
    )

    # Verify complete workflow
    assert len(readings) == 3  # fatigue, mood, sleep
    assert all(r.athlete_id == athlete.athlete_id for r in readings)
    assert all(r.tenant_id == tenant_id for r in readings)
    assert all(r.source == "wellness_sync" for r in readings)
