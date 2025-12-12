#!/usr/bin/env python3
"""
Bulk Sync Migration Script.

Migrates all existing data from System A to System B:
- Players → Athletes
- WellnessData → WellnessReadings
- TrainingSessions → Sessions

Features:
- Idempotent design (safe to re-run)
- Progress logging
- Dry-run mode for testing
- Batch processing for performance
- Detailed statistics and reporting
"""

import argparse
import asyncio
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List
from uuid import UUID

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models.player import Player
from app.models.wellness import WellnessData
from app.models.session import TrainingSession
from app.models.sessions_wellness import Athlete, WellnessReading, Session
from app.services.sync_service import SyncService
from app.services.sync_monitor import SyncMonitor, SyncOperationType

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class BulkSyncMigration:
    """Handles bulk migration of data from System A to System B."""

    def __init__(
        self,
        db: AsyncSession,
        tenant_id: UUID,
        batch_size: int = 100,
        dry_run: bool = False,
    ):
        """
        Initialize bulk migration.

        Args:
            db: Database session
            tenant_id: Tenant/organization UUID
            batch_size: Number of records to process per batch
            dry_run: If True, simulate migration without committing
        """
        self.db = db
        self.tenant_id = tenant_id
        self.batch_size = batch_size
        self.dry_run = dry_run
        self.stats: Dict[str, int] = {
            "players_total": 0,
            "players_synced": 0,
            "players_failed": 0,
            "wellness_total": 0,
            "wellness_synced": 0,
            "wellness_failed": 0,
            "sessions_total": 0,
            "sessions_synced": 0,
            "sessions_failed": 0,
        }

    async def migrate_players(self) -> None:
        """Migrate all players to athletes."""
        logger.info("Starting player migration...")

        # Get total count
        count_stmt = select(Player)
        result = await self.db.execute(count_stmt)
        players = result.scalars().all()
        total = len(players)

        self.stats["players_total"] = total
        logger.info(f"Found {total} players to migrate")

        if self.dry_run:
            logger.info("[DRY RUN] Would migrate players, skipping actual sync")
            return

        # Process in batches
        for i in range(0, total, self.batch_size):
            batch = players[i : i + self.batch_size]
            logger.info(f"Processing player batch {i // self.batch_size + 1} ({i + 1}-{min(i + len(batch), total)} of {total})")

            for player in batch:
                start_time = datetime.utcnow()
                try:
                    # Check if athlete already exists
                    check_stmt = select(Athlete).where(
                        Athlete.tenant_id == self.tenant_id,
                        Athlete.player_id == player.id,
                    )
                    check_result = await self.db.execute(check_stmt)
                    existing_athlete = check_result.scalar_one_or_none()

                    if existing_athlete:
                        logger.debug(f"Player {player.id} already synced to athlete {existing_athlete.athlete_id}")
                        self.stats["players_synced"] += 1
                        continue

                    # Sync player to athlete
                    athlete = await SyncService.sync_player_to_athlete(
                        db=self.db,
                        player=player,
                        tenant_id=self.tenant_id,
                    )
                    await self.db.flush()

                    # Record success
                    duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
                    await SyncMonitor.record_sync_success(
                        db=self.db,
                        operation_type=SyncOperationType.BULK_MIGRATION,
                        tenant_id=self.tenant_id,
                        source_id=player.id,
                        target_id=athlete.athlete_id,
                        duration_ms=duration_ms,
                        metadata={"entity_type": "player"},
                    )

                    self.stats["players_synced"] += 1
                    logger.debug(f"Synced player {player.id} → athlete {athlete.athlete_id}")

                except Exception as e:
                    self.stats["players_failed"] += 1
                    duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000

                    await SyncMonitor.record_sync_failure(
                        db=self.db,
                        operation_type=SyncOperationType.BULK_MIGRATION,
                        tenant_id=self.tenant_id,
                        source_id=player.id,
                        error_message=str(e),
                        duration_ms=duration_ms,
                        metadata={"entity_type": "player"},
                    )

                    logger.error(f"Failed to sync player {player.id}: {str(e)}")

            # Commit batch
            await self.db.commit()
            logger.info(f"Committed batch (synced: {self.stats['players_synced']}, failed: {self.stats['players_failed']})")

        logger.info(f"Player migration complete: {self.stats['players_synced']}/{total} synced, {self.stats['players_failed']} failed")

    async def migrate_wellness_data(self) -> None:
        """Migrate all wellness data to wellness readings."""
        logger.info("Starting wellness data migration...")

        # Get total count
        count_stmt = select(WellnessData)
        result = await self.db.execute(count_stmt)
        wellness_records = result.scalars().all()
        total = len(wellness_records)

        self.stats["wellness_total"] = total
        logger.info(f"Found {total} wellness records to migrate")

        if self.dry_run:
            logger.info("[DRY RUN] Would migrate wellness data, skipping actual sync")
            return

        # Process in batches
        for i in range(0, total, self.batch_size):
            batch = wellness_records[i : i + self.batch_size]
            logger.info(f"Processing wellness batch {i // self.batch_size + 1} ({i + 1}-{min(i + len(batch), total)} of {total})")

            for wellness in batch:
                start_time = datetime.utcnow()
                try:
                    # Check if readings already exist for this wellness record
                    # We'll check if there's an existing reading for the same athlete and date
                    athlete_stmt = select(Athlete).where(
                        Athlete.tenant_id == self.tenant_id,
                        Athlete.player_id == wellness.player_id,
                    )
                    athlete_result = await self.db.execute(athlete_stmt)
                    athlete = athlete_result.scalar_one_or_none()

                    if athlete:
                        # Check for existing readings
                        event_ts = datetime.combine(wellness.date, datetime.min.time())
                        check_stmt = select(WellnessReading).where(
                            WellnessReading.tenant_id == self.tenant_id,
                            WellnessReading.athlete_id == athlete.athlete_id,
                            WellnessReading.event_ts == event_ts,
                            WellnessReading.source == "wellness_sync",
                        )
                        check_result = await self.db.execute(check_stmt)
                        existing_readings = check_result.scalars().all()

                        if existing_readings:
                            logger.debug(f"Wellness {wellness.id} already synced ({len(existing_readings)} readings)")
                            self.stats["wellness_synced"] += 1
                            continue

                    # Sync wellness to readings
                    readings = await SyncService.sync_wellness_data_to_readings(
                        db=self.db,
                        wellness_data=wellness,
                        tenant_id=self.tenant_id,
                    )
                    await self.db.flush()

                    # Record success
                    duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
                    await SyncMonitor.record_sync_success(
                        db=self.db,
                        operation_type=SyncOperationType.BULK_MIGRATION,
                        tenant_id=self.tenant_id,
                        source_id=wellness.id,
                        target_id=readings[0].id if readings else None,
                        duration_ms=duration_ms,
                        metadata={"entity_type": "wellness", "readings_count": len(readings)},
                    )

                    self.stats["wellness_synced"] += 1
                    logger.debug(f"Synced wellness {wellness.id} → {len(readings)} readings")

                except Exception as e:
                    self.stats["wellness_failed"] += 1
                    duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000

                    await SyncMonitor.record_sync_failure(
                        db=self.db,
                        operation_type=SyncOperationType.BULK_MIGRATION,
                        tenant_id=self.tenant_id,
                        source_id=wellness.id,
                        error_message=str(e),
                        duration_ms=duration_ms,
                        metadata={"entity_type": "wellness"},
                    )

                    logger.error(f"Failed to sync wellness {wellness.id}: {str(e)}")

            # Commit batch
            await self.db.commit()
            logger.info(f"Committed batch (synced: {self.stats['wellness_synced']}, failed: {self.stats['wellness_failed']})")

        logger.info(f"Wellness migration complete: {self.stats['wellness_synced']}/{total} synced, {self.stats['wellness_failed']} failed")

    async def migrate_training_sessions(self) -> None:
        """Migrate all training sessions to sessions."""
        logger.info("Starting training session migration...")

        # Get total count
        count_stmt = select(TrainingSession)
        result = await self.db.execute(count_stmt)
        training_sessions = result.scalars().all()
        total = len(training_sessions)

        self.stats["sessions_total"] = total
        logger.info(f"Found {total} training sessions to migrate")

        if self.dry_run:
            logger.info("[DRY RUN] Would migrate training sessions, skipping actual sync")
            return

        # Process in batches
        for i in range(0, total, self.batch_size):
            batch = training_sessions[i : i + self.batch_size]
            logger.info(f"Processing session batch {i // self.batch_size + 1} ({i + 1}-{min(i + len(batch), total)} of {total})")

            for training_session in batch:
                start_time = datetime.utcnow()
                try:
                    # Check if session already exists
                    check_stmt = select(Session).where(
                        Session.tenant_id == self.tenant_id,
                        Session.team_id == training_session.team_id,
                        Session.start_ts == training_session.session_date,
                    )
                    check_result = await self.db.execute(check_stmt)
                    existing_session = check_result.scalar_one_or_none()

                    if existing_session:
                        logger.debug(f"Training session {training_session.id} already synced to session {existing_session.session_id}")
                        self.stats["sessions_synced"] += 1
                        continue

                    # Sync training session to session
                    session = await SyncService.sync_training_session_to_session(
                        db=self.db,
                        training_session=training_session,
                        tenant_id=self.tenant_id,
                    )
                    await self.db.flush()

                    # Record success
                    duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
                    await SyncMonitor.record_sync_success(
                        db=self.db,
                        operation_type=SyncOperationType.BULK_MIGRATION,
                        tenant_id=self.tenant_id,
                        source_id=training_session.id,
                        target_id=session.session_id,
                        duration_ms=duration_ms,
                        metadata={"entity_type": "training_session"},
                    )

                    self.stats["sessions_synced"] += 1
                    logger.debug(f"Synced training session {training_session.id} → session {session.session_id}")

                except Exception as e:
                    self.stats["sessions_failed"] += 1
                    duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000

                    await SyncMonitor.record_sync_failure(
                        db=self.db,
                        operation_type=SyncOperationType.BULK_MIGRATION,
                        tenant_id=self.tenant_id,
                        source_id=training_session.id,
                        error_message=str(e),
                        duration_ms=duration_ms,
                        metadata={"entity_type": "training_session"},
                    )

                    logger.error(f"Failed to sync training session {training_session.id}: {str(e)}")

            # Commit batch
            await self.db.commit()
            logger.info(f"Committed batch (synced: {self.stats['sessions_synced']}, failed: {self.stats['sessions_failed']})")

        logger.info(f"Session migration complete: {self.stats['sessions_synced']}/{total} synced, {self.stats['sessions_failed']} failed")

    async def run(self) -> Dict[str, int]:
        """
        Run the complete bulk migration.

        Returns:
            Statistics dict
        """
        start_time = datetime.utcnow()

        logger.info("=" * 80)
        logger.info("BULK SYNC MIGRATION STARTED")
        logger.info(f"Tenant ID: {self.tenant_id}")
        logger.info(f"Batch Size: {self.batch_size}")
        logger.info(f"Dry Run: {self.dry_run}")
        logger.info("=" * 80)

        try:
            # Migrate in order: Players → Wellness → Sessions
            await self.migrate_players()
            await self.migrate_wellness_data()
            await self.migrate_training_sessions()

            duration = (datetime.utcnow() - start_time).total_seconds()

            logger.info("=" * 80)
            logger.info("BULK SYNC MIGRATION COMPLETED")
            logger.info(f"Total Duration: {duration:.2f}s")
            logger.info("-" * 80)
            logger.info("STATISTICS:")
            logger.info(f"  Players: {self.stats['players_synced']}/{self.stats['players_total']} (failed: {self.stats['players_failed']})")
            logger.info(f"  Wellness: {self.stats['wellness_synced']}/{self.stats['wellness_total']} (failed: {self.stats['wellness_failed']})")
            logger.info(f"  Sessions: {self.stats['sessions_synced']}/{self.stats['sessions_total']} (failed: {self.stats['sessions_failed']})")
            logger.info("=" * 80)

            return self.stats

        except Exception as e:
            logger.error(f"Migration failed: {str(e)}")
            raise


async def main():
    """Main entry point for the migration script."""
    parser = argparse.ArgumentParser(description="Bulk sync migration from System A to System B")
    parser.add_argument(
        "--tenant-id",
        type=str,
        required=True,
        help="Tenant/Organization UUID",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=100,
        help="Number of records to process per batch (default: 100)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simulate migration without committing changes",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging",
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    tenant_id = UUID(args.tenant_id)

    # Get database session
    async for db in get_session():
        try:
            migration = BulkSyncMigration(
                db=db,
                tenant_id=tenant_id,
                batch_size=args.batch_size,
                dry_run=args.dry_run,
            )

            stats = await migration.run()

            # Exit code based on failures
            total_failed = stats["players_failed"] + stats["wellness_failed"] + stats["sessions_failed"]
            sys.exit(1 if total_failed > 0 else 0)

        except Exception as e:
            logger.error(f"Migration error: {str(e)}")
            sys.exit(1)
        finally:
            break


if __name__ == "__main__":
    asyncio.run(main())
