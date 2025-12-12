#!/usr/bin/env python3
"""
Seed Sync Operations for Demo/Testing.

Creates sample sync operations with various statuses, durations, and timestamps
to populate the monitoring dashboard with realistic data.
"""

import argparse
import asyncio
import logging
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_async_session
from app.services.sync_monitor import SyncMonitor, SyncOperationType

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def seed_sync_operations(
    db: AsyncSession,
    tenant_id: UUID,
    days: int = 7,
    operations_per_day: int = 50,
    success_rate: float = 0.95,
) -> int:
    """
    Seed sync operations for demo/testing.

    Args:
        db: Database session
        tenant_id: Tenant UUID
        days: Number of days to seed (going back from today)
        operations_per_day: Average operations per day
        success_rate: Probability of success (0.0 - 1.0)

    Returns:
        Number of operations created
    """
    operation_types = [
        SyncOperationType.PLAYER_TO_ATHLETE,
        SyncOperationType.WELLNESS_TO_READINGS,
        SyncOperationType.SESSION_TO_SESSION,
        SyncOperationType.BULK_MIGRATION,
    ]

    error_messages = [
        "Connection timeout to database",
        "Invalid data format in source record",
        "Foreign key constraint violation",
        "Duplicate entry detected",
        "Network connection lost",
        "Player not found in System A",
        "Athlete already exists for player",
        "Invalid tenant_id provided",
        "Missing required field: player_id",
        "Transaction deadlock detected",
    ]

    count = 0
    now = datetime.utcnow()

    logger.info(f"Seeding sync operations for {days} days with ~{operations_per_day} ops/day...")

    for day_offset in range(days):
        current_date = now - timedelta(days=day_offset)

        # Vary the number of operations per day (± 20%)
        num_operations = int(operations_per_day * random.uniform(0.8, 1.2))

        for _ in range(num_operations):
            # Random time within the day
            random_hour = random.randint(0, 23)
            random_minute = random.randint(0, 59)
            random_second = random.randint(0, 59)
            operation_time = current_date.replace(
                hour=random_hour,
                minute=random_minute,
                second=random_second,
            )

            # Random operation type
            operation_type = random.choice(operation_types)

            # Random source/target IDs
            source_id = uuid4()
            target_id = uuid4() if random.random() < success_rate else None

            # Random duration (10ms to 500ms for success, up to 2s for failures)
            is_success = random.random() < success_rate

            if is_success:
                duration_ms = random.uniform(10, 500)
            else:
                duration_ms = random.uniform(100, 2000)

            # Create metadata
            metadata = None
            if operation_type == SyncOperationType.WELLNESS_TO_READINGS:
                metadata = {"readings_count": random.randint(5, 15)}
            elif operation_type == SyncOperationType.BULK_MIGRATION:
                metadata = {"entity_type": random.choice(["player", "wellness", "training_session"])}

            # Record operation
            if is_success:
                await SyncMonitor.record_sync_success(
                    db=db,
                    operation_type=operation_type,
                    tenant_id=tenant_id,
                    source_id=source_id,
                    target_id=target_id,
                    duration_ms=duration_ms,
                    metadata=metadata,
                )
            else:
                error_message = random.choice(error_messages)
                await SyncMonitor.record_sync_failure(
                    db=db,
                    operation_type=operation_type,
                    tenant_id=tenant_id,
                    source_id=source_id,
                    error_message=error_message,
                    duration_ms=duration_ms,
                    metadata=metadata,
                )

            count += 1

            # Update created_at to match the operation time (manual override)
            from sqlalchemy import select, update
            from app.services.sync_monitor import SyncOperation

            # Get the most recent operation (the one we just created)
            stmt = select(SyncOperation).order_by(SyncOperation.created_at.desc()).limit(1)
            result = await db.execute(stmt)
            op = result.scalar_one_or_none()

            if op:
                # Update its created_at to our backdated time
                update_stmt = (
                    update(SyncOperation)
                    .where(SyncOperation.id == op.id)
                    .values(created_at=operation_time)
                )
                await db.execute(update_stmt)

        # Commit after each day
        await db.commit()
        logger.info(f"Seeded {num_operations} operations for day {day_offset + 1}/{days}")

    logger.info(f"Successfully seeded {count} sync operations")
    return count


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Seed sync operations for demo/testing")
    parser.add_argument(
        "--tenant-id",
        type=str,
        required=True,
        help="Tenant/Organization UUID",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=7,
        help="Number of days to seed (default: 7)",
    )
    parser.add_argument(
        "--operations-per-day",
        type=int,
        default=50,
        help="Average operations per day (default: 50)",
    )
    parser.add_argument(
        "--success-rate",
        type=float,
        default=0.95,
        help="Success rate (0.0-1.0, default: 0.95)",
    )

    args = parser.parse_args()

    tenant_id = UUID(args.tenant_id)

    if not (0.0 <= args.success_rate <= 1.0):
        logger.error("Success rate must be between 0.0 and 1.0")
        sys.exit(1)

    # Get database session
    async for db in get_async_session():
        try:
            count = await seed_sync_operations(
                db=db,
                tenant_id=tenant_id,
                days=args.days,
                operations_per_day=args.operations_per_day,
                success_rate=args.success_rate,
            )

            logger.info("=" * 80)
            logger.info(f"SEEDING COMPLETE: {count} operations created")
            logger.info("=" * 80)

            sys.exit(0)

        except Exception as e:
            logger.error(f"Seeding error: {str(e)}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
        finally:
            break


if __name__ == "__main__":
    asyncio.run(main())
