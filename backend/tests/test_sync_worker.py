"""
Tests for Sync Worker.
"""

import pytest
import asyncio
from uuid import uuid4
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.workers.sync_worker import SyncWorker
from app.models.player import Player
from app.models.wellness import WellnessData
from app.models.session import TrainingSession, SessionType
from app.models.sessions_wellness import Athlete, WellnessReading, Session
from app.services.sync_monitor import SyncMonitor, SyncOperationType, SyncOperationStatus


@pytest.fixture
def sync_worker():
    """Create a sync worker instance for testing."""
    return SyncWorker(max_retries=2, retry_delay=0.1)


@pytest.mark.asyncio
async def test_sync_worker_initialization():
    """Test worker initialization."""
    worker = SyncWorker(max_retries=3, retry_delay=1.0)

    assert worker.max_retries == 3
    assert worker.retry_delay == 1.0
    assert worker.running is False
    assert worker.queue is not None


@pytest.mark.asyncio
async def test_enqueue_player_sync(sync_worker: SyncWorker):
    """Test enqueueing a player sync job."""
    player_id = uuid4()
    tenant_id = uuid4()

    await sync_worker.enqueue_player_sync(player_id, tenant_id)

    assert sync_worker.get_queue_size() == 1


@pytest.mark.asyncio
async def test_enqueue_wellness_sync(sync_worker: SyncWorker):
    """Test enqueueing a wellness sync job."""
    wellness_id = uuid4()
    tenant_id = uuid4()

    await sync_worker.enqueue_wellness_sync(wellness_id, tenant_id)

    assert sync_worker.get_queue_size() == 1


@pytest.mark.asyncio
async def test_enqueue_session_sync(sync_worker: SyncWorker):
    """Test enqueueing a session sync job."""
    session_id = uuid4()
    tenant_id = uuid4()

    await sync_worker.enqueue_session_sync(session_id, tenant_id)

    assert sync_worker.get_queue_size() == 1


@pytest.mark.asyncio
async def test_process_player_sync_success(sync_worker: SyncWorker, db_session: AsyncSession):
    """Test successful player sync processing."""
    tenant_id = uuid4()

    # Create a player
    player = Player(
        first_name="Test",
        last_name="Player",
        date_of_birth=datetime(2000, 1, 1),
        position="midfielder",
    )
    db_session.add(player)
    await db_session.commit()
    await db_session.refresh(player)

    # Create job
    job = {
        "type": SyncOperationType.PLAYER_TO_ATHLETE,
        "player_id": player.id,
        "tenant_id": tenant_id,
        "priority": 0,
        "enqueued_at": datetime.utcnow(),
    }

    # Process job
    await sync_worker.process_job(db_session, job)
    await db_session.commit()

    # Verify athlete was created
    stmt = select(Athlete).where(
        Athlete.tenant_id == tenant_id,
        Athlete.player_id == player.id
    )
    result = await db_session.execute(stmt)
    athlete = result.scalar_one_or_none()

    assert athlete is not None
    assert athlete.player_id == player.id

    # Verify sync operation was recorded
    ops = await SyncMonitor.get_recent_operations(
        db=db_session,
        tenant_id=tenant_id,
        operation_type=SyncOperationType.PLAYER_TO_ATHLETE,
    )
    assert len(ops) > 0
    assert ops[0]["status"] == SyncOperationStatus.SUCCESS


@pytest.mark.asyncio
async def test_process_wellness_sync_success(sync_worker: SyncWorker, db_session: AsyncSession):
    """Test successful wellness sync processing."""
    tenant_id = uuid4()

    # Create a player
    player = Player(
        first_name="Test",
        last_name="Player",
        date_of_birth=datetime(2000, 1, 1),
        position="midfielder",
    )
    db_session.add(player)
    await db_session.commit()
    await db_session.refresh(player)

    # Create athlete
    athlete = Athlete(
        tenant_id=tenant_id,
        player_id=player.id,
        pii_token=f"pii_{player.id}",
    )
    db_session.add(athlete)
    await db_session.commit()

    # Create wellness data
    wellness = WellnessData(
        player_id=player.id,
        date=datetime.utcnow().date(),
        sleep_hours=8.0,
        sleep_quality=4,
        fatigue_rating=3,
        stress_rating=2,
        mood_rating=4,
    )
    db_session.add(wellness)
    await db_session.commit()
    await db_session.refresh(wellness)

    # Create job
    job = {
        "type": SyncOperationType.WELLNESS_TO_READINGS,
        "wellness_id": wellness.id,
        "tenant_id": tenant_id,
        "priority": 0,
        "enqueued_at": datetime.utcnow(),
    }

    # Process job
    await sync_worker.process_job(db_session, job)
    await db_session.commit()

    # Verify readings were created
    stmt = select(WellnessReading).where(
        WellnessReading.tenant_id == tenant_id,
        WellnessReading.athlete_id == athlete.athlete_id
    )
    result = await db_session.execute(stmt)
    readings = result.scalars().all()

    assert len(readings) > 0

    # Verify sync operation was recorded
    ops = await SyncMonitor.get_recent_operations(
        db=db_session,
        tenant_id=tenant_id,
        operation_type=SyncOperationType.WELLNESS_TO_READINGS,
    )
    assert len(ops) > 0
    assert ops[0]["status"] == SyncOperationStatus.SUCCESS


@pytest.mark.asyncio
async def test_process_session_sync_success(sync_worker: SyncWorker, db_session: AsyncSession):
    """Test successful session sync processing."""
    tenant_id = uuid4()
    team_id = uuid4()

    # Create training session
    training_session = TrainingSession(
        team_id=team_id,
        session_date=datetime.utcnow(),
        session_type=SessionType.TRAINING,
        duration_min=90,
    )
    db_session.add(training_session)
    await db_session.commit()
    await db_session.refresh(training_session)

    # Create job
    job = {
        "type": SyncOperationType.SESSION_TO_SESSION,
        "session_id": training_session.id,
        "tenant_id": tenant_id,
        "priority": 0,
        "enqueued_at": datetime.utcnow(),
    }

    # Process job
    await sync_worker.process_job(db_session, job)
    await db_session.commit()

    # Verify session was created
    stmt = select(Session).where(
        Session.tenant_id == tenant_id,
        Session.team_id == team_id
    )
    result = await db_session.execute(stmt)
    session = result.scalar_one_or_none()

    assert session is not None

    # Verify sync operation was recorded
    ops = await SyncMonitor.get_recent_operations(
        db=db_session,
        tenant_id=tenant_id,
        operation_type=SyncOperationType.SESSION_TO_SESSION,
    )
    assert len(ops) > 0
    assert ops[0]["status"] == SyncOperationStatus.SUCCESS


@pytest.mark.asyncio
async def test_process_player_sync_failure(sync_worker: SyncWorker, db_session: AsyncSession):
    """Test player sync failure handling."""
    tenant_id = uuid4()
    non_existent_player_id = uuid4()

    # Create job for non-existent player
    job = {
        "type": SyncOperationType.PLAYER_TO_ATHLETE,
        "player_id": non_existent_player_id,
        "tenant_id": tenant_id,
        "priority": 0,
        "enqueued_at": datetime.utcnow(),
    }

    # Process job (should fail)
    with pytest.raises(ValueError):
        await sync_worker.process_job(db_session, job)

    # Verify failure was recorded
    ops = await SyncMonitor.get_recent_operations(
        db=db_session,
        tenant_id=tenant_id,
        operation_type=SyncOperationType.PLAYER_TO_ATHLETE,
        status=SyncOperationStatus.FAILURE,
    )
    assert len(ops) > 0
    assert ops[0]["status"] == SyncOperationStatus.FAILURE
    assert ops[0]["error_message"] is not None


@pytest.mark.asyncio
async def test_retry_logic():
    """Test exponential backoff retry logic."""
    worker = SyncWorker(max_retries=3, retry_delay=0.01)

    call_count = 0
    max_calls = 0

    async def failing_function():
        nonlocal call_count, max_calls
        call_count += 1
        max_calls = max(max_calls, call_count)
        raise ValueError("Test error")

    # This should retry 3 times and then fail
    with pytest.raises(ValueError):
        await worker._execute_with_retry(failing_function)

    assert call_count == 3  # Initial + 2 retries


@pytest.mark.asyncio
async def test_retry_success_on_second_attempt():
    """Test that retry succeeds on second attempt."""
    worker = SyncWorker(max_retries=3, retry_delay=0.01)

    attempt = 0

    async def sometimes_failing_function():
        nonlocal attempt
        attempt += 1
        if attempt == 1:
            raise ValueError("First attempt fails")
        return "success"

    result = await worker._execute_with_retry(sometimes_failing_function)
    assert result == "success"
    assert attempt == 2


@pytest.mark.asyncio
async def test_queue_size(sync_worker: SyncWorker):
    """Test queue size tracking."""
    assert sync_worker.get_queue_size() == 0

    await sync_worker.enqueue_player_sync(uuid4(), uuid4())
    assert sync_worker.get_queue_size() == 1

    await sync_worker.enqueue_wellness_sync(uuid4(), uuid4())
    assert sync_worker.get_queue_size() == 2

    await sync_worker.enqueue_session_sync(uuid4(), uuid4())
    assert sync_worker.get_queue_size() == 3


@pytest.mark.asyncio
async def test_idempotency(sync_worker: SyncWorker, db_session: AsyncSession):
    """Test that syncing the same player twice is idempotent."""
    tenant_id = uuid4()

    # Create a player
    player = Player(
        first_name="Test",
        last_name="Player",
        date_of_birth=datetime(2000, 1, 1),
        position="midfielder",
    )
    db_session.add(player)
    await db_session.commit()
    await db_session.refresh(player)

    # Create job
    job = {
        "type": SyncOperationType.PLAYER_TO_ATHLETE,
        "player_id": player.id,
        "tenant_id": tenant_id,
        "priority": 0,
        "enqueued_at": datetime.utcnow(),
    }

    # Process job twice
    await sync_worker.process_job(db_session, job)
    await db_session.commit()

    # Count athletes before second sync
    stmt = select(Athlete).where(
        Athlete.tenant_id == tenant_id,
        Athlete.player_id == player.id
    )
    result = await db_session.execute(stmt)
    athletes_before = len(result.scalars().all())

    # Process again
    await sync_worker.process_job(db_session, job)
    await db_session.commit()

    # Count athletes after second sync
    result = await db_session.execute(stmt)
    athletes_after = len(result.scalars().all())

    # Should be the same (idempotent)
    assert athletes_before == athletes_after == 1
