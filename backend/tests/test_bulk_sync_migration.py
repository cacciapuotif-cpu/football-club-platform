"""
Tests for Bulk Sync Migration Script.
"""

import pytest
from datetime import datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.player import Player
from app.models.wellness import WellnessData
from app.models.session import TrainingSession, SessionType
from app.models.sessions_wellness import Athlete, WellnessReading, Session
from app.services.sync_monitor import SyncMonitor, SyncOperationType


# Import the BulkSyncMigration class from the script
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from bulk_sync_migration import BulkSyncMigration


@pytest.mark.asyncio
async def test_bulk_migration_initialization(db_session: AsyncSession):
    """Test bulk migration initialization."""
    tenant_id = uuid4()

    migration = BulkSyncMigration(
        db=db_session,
        tenant_id=tenant_id,
        batch_size=50,
        dry_run=False,
    )

    assert migration.tenant_id == tenant_id
    assert migration.batch_size == 50
    assert migration.dry_run is False
    assert migration.stats["players_total"] == 0


@pytest.mark.asyncio
async def test_migrate_players(db_session: AsyncSession):
    """Test player migration."""
    tenant_id = uuid4()

    # Create test players
    for i in range(5):
        player = Player(
            first_name=f"Player{i}",
            last_name="Test",
            date_of_birth=datetime(2000, 1, 1),
            position="midfielder",
        )
        db_session.add(player)

    await db_session.commit()

    # Run migration
    migration = BulkSyncMigration(
        db=db_session,
        tenant_id=tenant_id,
        batch_size=2,
        dry_run=False,
    )

    await migration.migrate_players()

    # Verify all players were migrated
    assert migration.stats["players_total"] == 5
    assert migration.stats["players_synced"] == 5
    assert migration.stats["players_failed"] == 0

    # Verify athletes were created
    stmt = select(Athlete).where(Athlete.tenant_id == tenant_id)
    result = await db_session.execute(stmt)
    athletes = result.scalars().all()
    assert len(athletes) == 5


@pytest.mark.asyncio
async def test_migrate_players_dry_run(db_session: AsyncSession):
    """Test player migration in dry-run mode."""
    tenant_id = uuid4()

    # Create test players
    for i in range(3):
        player = Player(
            first_name=f"Player{i}",
            last_name="Test",
            date_of_birth=datetime(2000, 1, 1),
            position="midfielder",
        )
        db_session.add(player)

    await db_session.commit()

    # Run migration in dry-run mode
    migration = BulkSyncMigration(
        db=db_session,
        tenant_id=tenant_id,
        batch_size=10,
        dry_run=True,
    )

    await migration.migrate_players()

    # Verify stats were updated
    assert migration.stats["players_total"] == 3

    # Verify NO athletes were created (dry run)
    stmt = select(Athlete).where(Athlete.tenant_id == tenant_id)
    result = await db_session.execute(stmt)
    athletes = result.scalars().all()
    assert len(athletes) == 0


@pytest.mark.asyncio
async def test_migrate_wellness_data(db_session: AsyncSession):
    """Test wellness data migration."""
    tenant_id = uuid4()

    # Create a player and athlete
    player = Player(
        first_name="Test",
        last_name="Player",
        date_of_birth=datetime(2000, 1, 1),
        position="midfielder",
    )
    db_session.add(player)
    await db_session.commit()
    await db_session.refresh(player)

    athlete = Athlete(
        tenant_id=tenant_id,
        player_id=player.id,
        pii_token=f"pii_{player.id}",
    )
    db_session.add(athlete)
    await db_session.commit()

    # Create wellness data
    for i in range(3):
        wellness = WellnessData(
            player_id=player.id,
            date=datetime.utcnow().date(),
            sleep_hours=8.0,
            sleep_quality=4,
            fatigue_rating=3,
        )
        db_session.add(wellness)

    await db_session.commit()

    # Run migration
    migration = BulkSyncMigration(
        db=db_session,
        tenant_id=tenant_id,
        batch_size=2,
        dry_run=False,
    )

    await migration.migrate_wellness_data()

    # Verify stats
    assert migration.stats["wellness_total"] == 3
    assert migration.stats["wellness_synced"] == 3
    assert migration.stats["wellness_failed"] == 0

    # Verify readings were created
    stmt = select(WellnessReading).where(
        WellnessReading.tenant_id == tenant_id,
        WellnessReading.athlete_id == athlete.athlete_id
    )
    result = await db_session.execute(stmt)
    readings = result.scalars().all()
    assert len(readings) > 0


@pytest.mark.asyncio
async def test_migrate_training_sessions(db_session: AsyncSession):
    """Test training session migration."""
    tenant_id = uuid4()
    team_id = uuid4()

    # Create training sessions
    for i in range(4):
        session = TrainingSession(
            team_id=team_id,
            session_date=datetime.utcnow(),
            session_type=SessionType.TRAINING,
            duration_min=90,
        )
        db_session.add(session)

    await db_session.commit()

    # Run migration
    migration = BulkSyncMigration(
        db=db_session,
        tenant_id=tenant_id,
        batch_size=2,
        dry_run=False,
    )

    await migration.migrate_training_sessions()

    # Verify stats
    assert migration.stats["sessions_total"] == 4
    assert migration.stats["sessions_synced"] == 4
    assert migration.stats["sessions_failed"] == 0

    # Verify sessions were created
    stmt = select(Session).where(
        Session.tenant_id == tenant_id,
        Session.team_id == team_id
    )
    result = await db_session.execute(stmt)
    sessions = result.scalars().all()
    assert len(sessions) == 4


@pytest.mark.asyncio
async def test_idempotent_migration(db_session: AsyncSession):
    """Test that migration is idempotent (can be run multiple times safely)."""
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

    # Run migration first time
    migration1 = BulkSyncMigration(
        db=db_session,
        tenant_id=tenant_id,
        batch_size=10,
        dry_run=False,
    )
    await migration1.migrate_players()

    # Count athletes after first migration
    stmt = select(Athlete).where(Athlete.tenant_id == tenant_id)
    result = await db_session.execute(stmt)
    count_after_first = len(result.scalars().all())

    # Run migration second time
    migration2 = BulkSyncMigration(
        db=db_session,
        tenant_id=tenant_id,
        batch_size=10,
        dry_run=False,
    )
    await migration2.migrate_players()

    # Count athletes after second migration
    result = await db_session.execute(stmt)
    count_after_second = len(result.scalars().all())

    # Should be the same (idempotent)
    assert count_after_first == count_after_second == 1


@pytest.mark.asyncio
async def test_full_migration_run(db_session: AsyncSession):
    """Test running the complete migration workflow."""
    tenant_id = uuid4()
    team_id = uuid4()

    # Create test data
    # Players
    for i in range(2):
        player = Player(
            first_name=f"Player{i}",
            last_name="Test",
            date_of_birth=datetime(2000, 1, 1),
            position="midfielder",
        )
        db_session.add(player)

    await db_session.commit()

    # Get players
    stmt = select(Player)
    result = await db_session.execute(stmt)
    players = result.scalars().all()

    # Wellness data
    for player in players:
        wellness = WellnessData(
            player_id=player.id,
            date=datetime.utcnow().date(),
            sleep_hours=8.0,
            sleep_quality=4,
        )
        db_session.add(wellness)

    # Training sessions
    for i in range(2):
        session = TrainingSession(
            team_id=team_id,
            session_date=datetime.utcnow(),
            session_type=SessionType.TRAINING,
            duration_min=90,
        )
        db_session.add(session)

    await db_session.commit()

    # Run full migration
    migration = BulkSyncMigration(
        db=db_session,
        tenant_id=tenant_id,
        batch_size=10,
        dry_run=False,
    )

    stats = await migration.run()

    # Verify all entities were migrated
    assert stats["players_synced"] == 2
    assert stats["wellness_synced"] == 2
    assert stats["sessions_synced"] == 2
    assert stats["players_failed"] == 0
    assert stats["wellness_failed"] == 0
    assert stats["sessions_failed"] == 0


@pytest.mark.asyncio
async def test_migration_records_operations(db_session: AsyncSession):
    """Test that migration records sync operations."""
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

    # Run migration
    migration = BulkSyncMigration(
        db=db_session,
        tenant_id=tenant_id,
        batch_size=10,
        dry_run=False,
    )
    await migration.migrate_players()

    # Verify sync operations were recorded
    ops = await SyncMonitor.get_recent_operations(
        db=db_session,
        tenant_id=tenant_id,
        operation_type=SyncOperationType.BULK_MIGRATION,
    )

    assert len(ops) > 0
    assert ops[0]["operation_type"] == SyncOperationType.BULK_MIGRATION


@pytest.mark.asyncio
async def test_batching(db_session: AsyncSession):
    """Test that batching works correctly."""
    tenant_id = uuid4()

    # Create 10 players
    for i in range(10):
        player = Player(
            first_name=f"Player{i}",
            last_name="Test",
            date_of_birth=datetime(2000, 1, 1),
            position="midfielder",
        )
        db_session.add(player)

    await db_session.commit()

    # Run migration with batch size of 3
    migration = BulkSyncMigration(
        db=db_session,
        tenant_id=tenant_id,
        batch_size=3,
        dry_run=False,
    )
    await migration.migrate_players()

    # All players should still be migrated despite batching
    assert migration.stats["players_synced"] == 10

    # Verify athletes were created
    stmt = select(Athlete).where(Athlete.tenant_id == tenant_id)
    result = await db_session.execute(stmt)
    athletes = result.scalars().all()
    assert len(athletes) == 10
