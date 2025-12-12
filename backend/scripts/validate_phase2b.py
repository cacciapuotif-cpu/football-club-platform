#!/usr/bin/env python3
"""
Phase 2B Validation Script.

Validates that all Phase 2B components are working correctly:
- Database schema and indexes
- Sync monitor service
- API endpoints
- Background worker (basic checks)
"""

import asyncio
import logging
import sys
from pathlib import Path
from uuid import uuid4

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import inspect, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.services.sync_monitor import SyncMonitor, SyncOperation, SyncOperationType
from app.workers.sync_worker import SyncWorker

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class Phase2BValidator:
    """Validator for Phase 2B components."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.successes: list[str] = []

    def add_error(self, message: str):
        """Add an error."""
        self.errors.append(f"❌ {message}")
        logger.error(message)

    def add_warning(self, message: str):
        """Add a warning."""
        self.warnings.append(f"⚠️  {message}")
        logger.warning(message)

    def add_success(self, message: str):
        """Add a success."""
        self.successes.append(f"✅ {message}")
        logger.info(message)

    async def validate_database_schema(self) -> bool:
        """Validate that sync_operations table exists with correct schema."""
        logger.info("Validating database schema...")

        try:
            # Check if table exists using SQL query
            result = await self.db.execute(
                text("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public' AND table_name = 'sync_operations'
                """)
            )
            table_exists = result.scalar() is not None

            if not table_exists:
                self.add_error("sync_operations table does not exist. Run: alembic upgrade head")
                return False

            self.add_success("sync_operations table exists")

            # Check indexes using SQL query
            result = await self.db.execute(
                text("""
                    SELECT indexname 
                    FROM pg_indexes 
                    WHERE tablename = 'sync_operations'
                """)
            )
            index_names = {row[0] for row in result.fetchall()}

            expected_indexes = {
                'ix_sync_operations_tenant_id',
                'ix_sync_operations_operation_type',
                'ix_sync_operations_status',
                'ix_sync_operations_created_at',
                'ix_sync_operations_tenant_created',
                'ix_sync_operations_tenant_type',
                'ix_sync_operations_tenant_status',
            }

            missing_indexes = expected_indexes - index_names
            if missing_indexes:
                self.add_warning(f"Missing indexes: {missing_indexes}")
            else:
                self.add_success("All expected indexes exist")

            return True

        except Exception as e:
            self.add_error(f"Database schema validation failed: {str(e)}")
            import traceback
            traceback.print_exc()
            return False

    async def validate_sync_monitor_service(self) -> bool:
        """Validate SyncMonitor service functionality."""
        logger.info("Validating SyncMonitor service...")

        try:
            tenant_id = uuid4()

            # Test record_sync_success
            op1 = await SyncMonitor.record_sync_success(
                db=self.db,
                operation_type=SyncOperationType.PLAYER_TO_ATHLETE,
                tenant_id=tenant_id,
                duration_ms=100.0,
            )
            await self.db.commit()
            self.add_success("record_sync_success() works")

            # Test record_sync_failure
            op2 = await SyncMonitor.record_sync_failure(
                db=self.db,
                operation_type=SyncOperationType.WELLNESS_TO_READINGS,
                tenant_id=tenant_id,
                error_message="Test error",
                duration_ms=200.0,
            )
            await self.db.commit()
            self.add_success("record_sync_failure() works")

            # Test calculate_sync_rates
            rates = await SyncMonitor.calculate_sync_rates(
                db=self.db,
                tenant_id=tenant_id,
            )
            if rates["total_operations"] >= 2:
                self.add_success("calculate_sync_rates() works")
            else:
                self.add_error(f"calculate_sync_rates() returned unexpected count: {rates}")

            # Test get_daily_stats
            stats = await SyncMonitor.get_daily_stats(
                db=self.db,
                tenant_id=tenant_id,
                days=7,
            )
            self.add_success(f"get_daily_stats() works (returned {len(stats)} records)")

            # Test get_recent_operations
            operations = await SyncMonitor.get_recent_operations(
                db=self.db,
                tenant_id=tenant_id,
                limit=10,
            )
            if len(operations) >= 2:
                self.add_success(f"get_recent_operations() works (returned {len(operations)} ops)")
            else:
                self.add_warning(f"get_recent_operations() returned only {len(operations)} ops")

            # Test export_metrics
            metrics = await SyncMonitor.export_metrics(
                db=self.db,
                tenant_id=tenant_id,
            )
            required_keys = ["overall_rates", "daily_stats", "operation_counts", "avg_durations_ms"]
            if all(k in metrics for k in required_keys):
                self.add_success("export_metrics() works")
            else:
                self.add_error(f"export_metrics() missing keys: {set(required_keys) - set(metrics.keys())}")

            # Test get_failure_summary
            summary = await SyncMonitor.get_failure_summary(
                db=self.db,
                tenant_id=tenant_id,
                hours=24,
            )
            if summary["failure_count"] >= 1:
                self.add_success("get_failure_summary() works")
            else:
                self.add_warning("get_failure_summary() returned 0 failures (expected at least 1)")

            # Cleanup
            await self.db.execute(
                text("DELETE FROM sync_operations WHERE tenant_id = :tenant_id"),
                {"tenant_id": str(tenant_id)}
            )
            await self.db.commit()

            return len(self.errors) == 0

        except Exception as e:
            self.add_error(f"SyncMonitor validation failed: {str(e)}")
            import traceback
            traceback.print_exc()
            return False

    async def validate_sync_worker(self) -> bool:
        """Validate SyncWorker basic functionality."""
        logger.info("Validating SyncWorker...")

        try:
            worker = SyncWorker(max_retries=2, retry_delay=0.1)

            # Test initialization
            if worker.max_retries == 2 and worker.retry_delay == 0.1:
                self.add_success("SyncWorker initialization works")
            else:
                self.add_error("SyncWorker initialization failed")

            # Test queue operations
            initial_size = worker.get_queue_size()
            await worker.enqueue_player_sync(uuid4(), uuid4())
            after_size = worker.get_queue_size()

            if after_size == initial_size + 1:
                self.add_success("SyncWorker queue operations work")
            else:
                self.add_error(f"SyncWorker queue size mismatch: {initial_size} -> {after_size}")

            return len(self.errors) == 0

        except Exception as e:
            self.add_error(f"SyncWorker validation failed: {str(e)}")
            return False

    async def validate_api_routes(self) -> bool:
        """Validate that API routes are registered."""
        logger.info("Validating API routes...")

        try:
            from app.main import app

            routes = [route.path for route in app.routes]

            expected_routes = [
                "/api/v1/sync/metrics",
                "/api/v1/sync/rates",
                "/api/v1/sync/daily-stats",
                "/api/v1/sync/recent-operations",
                "/api/v1/sync/failures",
                "/api/v1/sync/health",
            ]

            missing_routes = [r for r in expected_routes if r not in routes]

            if missing_routes:
                self.add_error(f"Missing API routes: {missing_routes}")
                return False
            else:
                self.add_success(f"All {len(expected_routes)} API routes registered")
                return True

        except Exception as e:
            self.add_error(f"API route validation failed: {str(e)}")
            return False

    async def run_all_validations(self) -> bool:
        """Run all validations."""
        logger.info("=" * 80)
        logger.info("PHASE 2B VALIDATION STARTING")
        logger.info("=" * 80)

        results = []

        # Run validations
        results.append(await self.validate_database_schema())
        results.append(await self.validate_sync_monitor_service())
        results.append(await self.validate_sync_worker())
        results.append(await self.validate_api_routes())

        # Print summary
        logger.info("")
        logger.info("=" * 80)
        logger.info("VALIDATION SUMMARY")
        logger.info("=" * 80)

        for success in self.successes:
            logger.info(success)

        if self.warnings:
            logger.info("")
            logger.info("WARNINGS:")
            for warning in self.warnings:
                logger.warning(warning)

        if self.errors:
            logger.info("")
            logger.info("ERRORS:")
            for error in self.errors:
                logger.error(error)

        logger.info("")
        logger.info("=" * 80)
        success_count = len([r for r in results if r])
        total_count = len(results)
        logger.info(f"RESULT: {success_count}/{total_count} validation groups passed")

        if all(results):
            logger.info("✅ ALL VALIDATIONS PASSED")
            logger.info("=" * 80)
            return True
        else:
            logger.error("❌ SOME VALIDATIONS FAILED")
            logger.info("=" * 80)
            return False


async def main():
    """Main entry point."""
    async for db in get_session():
        try:
            validator = Phase2BValidator(db)
            success = await validator.run_all_validations()

            sys.exit(0 if success else 1)

        except Exception as e:
            logger.error(f"Validation error: {str(e)}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
        finally:
            break


if __name__ == "__main__":
    asyncio.run(main())
