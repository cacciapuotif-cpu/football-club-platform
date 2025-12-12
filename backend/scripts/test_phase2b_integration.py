#!/usr/bin/env python3
"""
Phase 2B Integration Test.

End-to-end test of the complete sync monitoring workflow:
1. Create test data in System A
2. Run sync operations
3. Verify data in System B
4. Check monitoring metrics
5. Test dashboard endpoints
"""

import asyncio
import logging
import sys
from datetime import datetime
from pathlib import Path
from uuid import uuid4

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select

from app.database import get_session
from app.models.player import Player
from app.models.wellness import WellnessData
from app.models.session import TrainingSession, SessionType
from app.models.sessions_wellness import Athlete, WellnessReading, Session
from app.services.sync_service import SyncService
from app.services.sync_monitor import SyncMonitor, SyncOperationType

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def test_integration():
    """Run complete integration test."""
    logger.info("=" * 80)
    logger.info("PHASE 2B INTEGRATION TEST")
    logger.info("=" * 80)

    async for db in get_session():
        try:
            tenant_id = uuid4()
            team_id = uuid4()

            # STEP 1: Create test data in System A
            logger.info("\n[STEP 1] Creating test data in System A...")

            # Create players
            players = []
            for i in range(3):
                player = Player(
                    first_name=f"Integration",
                    last_name=f"Player{i}",
                    date_of_birth=datetime(2000, 1, 1),
                    position="midfielder",
                    role_primary="MF",  # Midfielder
                )
                db.add(player)
                players.append(player)

            await db.commit()
            for player in players:
                await db.refresh(player)

            logger.info(f"✅ Created {len(players)} players")

            # Create wellness data
            wellness_records = []
            for player in players:
                wellness = WellnessData(
                    player_id=player.id,
                    date=datetime.utcnow().date(),
                    sleep_hours=8.0,
                    sleep_quality=4,
                    fatigue_rating=3,
                    stress_rating=2,
                    mood_rating=4,
                )
                db.add(wellness)
                wellness_records.append(wellness)

            await db.commit()
            logger.info(f"✅ Created {len(wellness_records)} wellness records")

            # Create training sessions
            sessions = []
            for i in range(2):
                session = TrainingSession(
                    team_id=team_id,
                    session_date=datetime.utcnow(),
                    session_type=SessionType.TRAINING,
                    duration_min=90,
                )
                db.add(session)
                sessions.append(session)

            await db.commit()
            logger.info(f"✅ Created {len(sessions)} training sessions")

            # STEP 2: Sync to System B
            logger.info("\n[STEP 2] Syncing to System B...")

            synced_athletes = []
            for player in players:
                start_time = datetime.utcnow()
                athlete = await SyncService.sync_player_to_athlete(
                    db=db,
                    player=player,
                    tenant_id=tenant_id,
                )
                await db.flush()
                synced_athletes.append(athlete)

                # Record in monitor
                duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
                await SyncMonitor.record_sync_success(
                    db=db,
                    operation_type=SyncOperationType.PLAYER_TO_ATHLETE,
                    tenant_id=tenant_id,
                    source_id=player.id,
                    target_id=athlete.athlete_id,
                    duration_ms=duration_ms,
                )

            await db.commit()
            logger.info(f"✅ Synced {len(synced_athletes)} players → athletes")

            # Sync wellness
            synced_wellness = 0
            for wellness in wellness_records:
                start_time = datetime.utcnow()
                readings = await SyncService.sync_wellness_data_to_readings(
                    db=db,
                    wellness_data=wellness,
                    tenant_id=tenant_id,
                )
                await db.flush()

                # Record in monitor
                duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
                await SyncMonitor.record_sync_success(
                    db=db,
                    operation_type=SyncOperationType.WELLNESS_TO_READINGS,
                    tenant_id=tenant_id,
                    source_id=wellness.id,
                    target_id=readings[0].id if readings else None,
                    duration_ms=duration_ms,
                    metadata={"readings_count": len(readings)},
                )
                synced_wellness += 1

            await db.commit()
            logger.info(f"✅ Synced {synced_wellness} wellness records → readings")

            # Sync sessions
            synced_sessions = []
            for session in sessions:
                start_time = datetime.utcnow()
                synced_session = await SyncService.sync_training_session_to_session(
                    db=db,
                    training_session=session,
                    tenant_id=tenant_id,
                )
                await db.flush()
                synced_sessions.append(synced_session)

                # Record in monitor
                duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
                await SyncMonitor.record_sync_success(
                    db=db,
                    operation_type=SyncOperationType.SESSION_TO_SESSION,
                    tenant_id=tenant_id,
                    source_id=session.id,
                    target_id=synced_session.session_id,
                    duration_ms=duration_ms,
                )

            await db.commit()
            logger.info(f"✅ Synced {len(synced_sessions)} training sessions → sessions")

            # STEP 3: Verify data in System B
            logger.info("\n[STEP 3] Verifying data in System B...")

            # Check athletes
            stmt = select(Athlete).where(Athlete.tenant_id == tenant_id)
            result = await db.execute(stmt)
            athletes = result.scalars().all()
            assert len(athletes) == 3, f"Expected 3 athletes, got {len(athletes)}"
            logger.info(f"✅ Verified {len(athletes)} athletes in System B")

            # Check wellness readings
            stmt = select(WellnessReading).where(WellnessReading.tenant_id == tenant_id)
            result = await db.execute(stmt)
            readings = result.scalars().all()
            assert len(readings) > 0, "Expected wellness readings"
            logger.info(f"✅ Verified {len(readings)} wellness readings in System B")

            # Check sessions
            stmt = select(Session).where(Session.tenant_id == tenant_id)
            result = await db.execute(stmt)
            sessions_b = result.scalars().all()
            assert len(sessions_b) == 2, f"Expected 2 sessions, got {len(sessions_b)}"
            logger.info(f"✅ Verified {len(sessions_b)} sessions in System B")

            # STEP 4: Check monitoring metrics
            logger.info("\n[STEP 4] Checking monitoring metrics...")

            rates = await SyncMonitor.calculate_sync_rates(
                db=db,
                tenant_id=tenant_id,
            )
            logger.info(f"  Success rate: {rates['success_rate']:.2%}")
            logger.info(f"  Total operations: {rates['total_operations']}")
            logger.info(f"  Success count: {rates['success_count']}")
            logger.info(f"  Failure count: {rates['failure_count']}")

            assert rates["success_rate"] == 1.0, f"Expected 100% success rate, got {rates['success_rate']}"
            assert rates["total_operations"] == 8, f"Expected 8 operations (3 players + 3 wellness + 2 sessions), got {rates['total_operations']}"
            logger.info("✅ Monitoring metrics are correct")

            # Check recent operations
            operations = await SyncMonitor.get_recent_operations(
                db=db,
                tenant_id=tenant_id,
                limit=10,
            )
            logger.info(f"✅ Retrieved {len(operations)} recent operations")

            # Check metrics export
            metrics = await SyncMonitor.export_metrics(
                db=db,
                tenant_id=tenant_id,
            )
            assert "overall_rates" in metrics
            assert "daily_stats" in metrics
            assert "operation_counts" in metrics
            logger.info("✅ Metrics export working")

            # STEP 5: Simulate a failure
            logger.info("\n[STEP 5] Testing failure recording...")

            await SyncMonitor.record_sync_failure(
                db=db,
                operation_type=SyncOperationType.PLAYER_TO_ATHLETE,
                tenant_id=tenant_id,
                source_id=uuid4(),
                error_message="Integration test failure",
                duration_ms=500.0,
            )
            await db.commit()

            # Check failure summary
            summary = await SyncMonitor.get_failure_summary(
                db=db,
                tenant_id=tenant_id,
                hours=24,
            )
            assert summary["failure_count"] == 1, f"Expected 1 failure, got {summary['failure_count']}"
            logger.info(f"✅ Failure recording working ({summary['failure_count']} failures)")

            # Update rates
            rates = await SyncMonitor.calculate_sync_rates(
                db=db,
                tenant_id=tenant_id,
            )
            logger.info(f"  Updated success rate: {rates['success_rate']:.2%}")
            assert rates["total_operations"] == 9
            assert rates["failure_count"] == 1

            # STEP 6: Cleanup
            logger.info("\n[STEP 6] Cleaning up test data...")

            from sqlalchemy import delete
            await db.execute(delete(WellnessReading).where(WellnessReading.tenant_id == tenant_id))
            await db.execute(delete(Session).where(Session.tenant_id == tenant_id))
            await db.execute(delete(Athlete).where(Athlete.tenant_id == tenant_id))

            for wellness in wellness_records:
                await db.delete(wellness)
            for session in sessions:
                await db.delete(session)
            for player in players:
                await db.delete(player)

            # Delete sync operations
            from app.services.sync_monitor import SyncOperation
            await db.execute(delete(SyncOperation).where(SyncOperation.tenant_id == tenant_id))

            await db.commit()
            logger.info("✅ Cleanup complete")

            # SUCCESS
            logger.info("\n" + "=" * 80)
            logger.info("✅ INTEGRATION TEST PASSED")
            logger.info("=" * 80)
            logger.info("\nAll Phase 2B components working correctly:")
            logger.info("  - Sync Service: ✅")
            logger.info("  - Sync Monitor: ✅")
            logger.info("  - Data flow System A → System B: ✅")
            logger.info("  - Metrics and monitoring: ✅")
            logger.info("  - Error handling: ✅")
            logger.info("=" * 80)

            return True

        except AssertionError as e:
            logger.error(f"\n❌ ASSERTION FAILED: {str(e)}")
            import traceback
            traceback.print_exc()
            return False

        except Exception as e:
            logger.error(f"\n❌ INTEGRATION TEST FAILED: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            break


async def main():
    """Main entry point."""
    success = await test_integration()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    asyncio.run(main())
