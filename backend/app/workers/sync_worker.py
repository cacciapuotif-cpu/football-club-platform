"""
Background Worker for Sync Operations.

Provides:
- Async job queue for sync operations
- Retry logic with exponential backoff
- Error handling and logging
- Batch processing capabilities
"""

import asyncio
import io
import logging
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.player import Player
from app.models.wellness import WellnessData
from app.models.session import TrainingSession
from app.models.import_jobs import DataImportJob, ImportJobStatus
from app.services.sync_service import SyncService
from app.services.sync_monitor import SyncMonitor, SyncOperationType
from app.services.ingestion_service import IngestionService
from app.services.storage import storage_service

logger = logging.getLogger(__name__)


class SyncWorker:
    """Background worker for processing sync operations."""

    def __init__(self, max_retries: int = 3, retry_delay: float = 1.0):
        """
        Initialize the sync worker.

        Args:
            max_retries: Maximum number of retry attempts
            retry_delay: Initial delay between retries in seconds (exponential backoff)
        """
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.queue: asyncio.Queue = asyncio.Queue()
        self.running = False

    async def enqueue_player_sync(
        self,
        player_id: UUID,
        tenant_id: UUID,
        priority: int = 0,
    ) -> None:
        """
        Enqueue a player sync operation.

        Args:
            player_id: Player UUID to sync
            tenant_id: Tenant UUID
            priority: Priority level (lower = higher priority)
        """
        await self.queue.put({
            "type": SyncOperationType.PLAYER_TO_ATHLETE,
            "player_id": player_id,
            "tenant_id": tenant_id,
            "priority": priority,
            "enqueued_at": datetime.utcnow(),
        })

    async def enqueue_wellness_sync(
        self,
        wellness_id: UUID,
        tenant_id: UUID,
        priority: int = 0,
    ) -> None:
        """
        Enqueue a wellness data sync operation.

        Args:
            wellness_id: WellnessData UUID to sync
            tenant_id: Tenant UUID
            priority: Priority level (lower = higher priority)
        """
        await self.queue.put({
            "type": SyncOperationType.WELLNESS_TO_READINGS,
            "wellness_id": wellness_id,
            "tenant_id": tenant_id,
            "priority": priority,
            "enqueued_at": datetime.utcnow(),
        })

    async def enqueue_session_sync(
        self,
        session_id: UUID,
        tenant_id: UUID,
        priority: int = 0,
    ) -> None:
        """
        Enqueue a training session sync operation.

        Args:
            session_id: TrainingSession UUID to sync
            tenant_id: Tenant UUID
            priority: Priority level (lower = higher priority)
        """
        await self.queue.put({
            "type": SyncOperationType.SESSION_TO_SESSION,
            "session_id": session_id,
            "tenant_id": tenant_id,
            "priority": priority,
            "enqueued_at": datetime.utcnow(),
        })

    async def enqueue_import_job(
        self,
        job_id: UUID,
        organization_id: UUID,
        priority: int = 0,
    ) -> None:
        """
        Enqueue a data import job.

        Args:
            job_id: DataImportJob UUID to process
            organization_id: Organization UUID
            priority: Priority level (lower = higher priority)
        """
        await self.queue.put({
            "type": "IMPORT_JOB",
            "job_id": job_id,
            "organization_id": organization_id,
            "priority": priority,
            "enqueued_at": datetime.utcnow(),
        })

    async def _execute_with_retry(
        self,
        func: Callable,
        *args,
        **kwargs,
    ) -> Any:
        """
        Execute a function with exponential backoff retry logic.

        Args:
            func: Async function to execute
            *args: Positional arguments for the function
            **kwargs: Keyword arguments for the function

        Returns:
            Result from the function

        Raises:
            Exception: If all retries are exhausted
        """
        last_exception = None

        for attempt in range(self.max_retries):
            try:
                result = await func(*args, **kwargs)
                if attempt > 0:
                    logger.info(f"Successfully executed after {attempt + 1} attempts")
                return result
            except Exception as e:
                last_exception = e
                if attempt < self.max_retries - 1:
                    delay = self.retry_delay * (2 ** attempt)  # Exponential backoff
                    logger.warning(
                        f"Attempt {attempt + 1}/{self.max_retries} failed: {str(e)}. "
                        f"Retrying in {delay}s..."
                    )
                    await asyncio.sleep(delay)
                else:
                    logger.error(f"All {self.max_retries} attempts failed: {str(e)}")

        raise last_exception

    async def _process_player_sync(
        self,
        db: AsyncSession,
        job: Dict,
    ) -> None:
        """
        Process a player sync job.

        Args:
            db: Database session
            job: Job data dict
        """
        start_time = datetime.utcnow()
        player_id = job["player_id"]
        tenant_id = job["tenant_id"]

        try:
            # Fetch player
            from sqlalchemy import select
            stmt = select(Player).where(Player.id == player_id)
            result = await db.execute(stmt)
            player = result.scalar_one_or_none()

            if not player:
                raise ValueError(f"Player {player_id} not found")

            # Sync player to athlete
            athlete = await self._execute_with_retry(
                SyncService.sync_player_to_athlete,
                db=db,
                player=player,
                tenant_id=tenant_id,
            )

            await db.commit()

            # Record success
            duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
            await SyncMonitor.record_sync_success(
                db=db,
                operation_type=SyncOperationType.PLAYER_TO_ATHLETE,
                tenant_id=tenant_id,
                source_id=player_id,
                target_id=athlete.athlete_id,
                duration_ms=duration_ms,
            )
            await db.commit()

            logger.info(f"Successfully synced player {player_id} to athlete {athlete.athlete_id}")

        except Exception as e:
            await db.rollback()
            duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000

            # Record failure
            await SyncMonitor.record_sync_failure(
                db=db,
                operation_type=SyncOperationType.PLAYER_TO_ATHLETE,
                tenant_id=tenant_id,
                source_id=player_id,
                error_message=str(e),
                duration_ms=duration_ms,
            )
            await db.commit()

            logger.error(f"Failed to sync player {player_id}: {str(e)}")
            raise

    async def _process_wellness_sync(
        self,
        db: AsyncSession,
        job: Dict,
    ) -> None:
        """
        Process a wellness data sync job.

        Args:
            db: Database session
            job: Job data dict
        """
        start_time = datetime.utcnow()
        wellness_id = job["wellness_id"]
        tenant_id = job["tenant_id"]

        try:
            # Fetch wellness data
            from sqlalchemy import select
            stmt = select(WellnessData).where(WellnessData.id == wellness_id)
            result = await db.execute(stmt)
            wellness = result.scalar_one_or_none()

            if not wellness:
                raise ValueError(f"WellnessData {wellness_id} not found")

            # Sync wellness to readings
            readings = await self._execute_with_retry(
                SyncService.sync_wellness_data_to_readings,
                db=db,
                wellness_data=wellness,
                tenant_id=tenant_id,
            )

            await db.commit()

            # Record success
            duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
            await SyncMonitor.record_sync_success(
                db=db,
                operation_type=SyncOperationType.WELLNESS_TO_READINGS,
                tenant_id=tenant_id,
                source_id=wellness_id,
                target_id=readings[0].id if readings else None,
                duration_ms=duration_ms,
                metadata={"readings_count": len(readings)},
            )
            await db.commit()

            logger.info(f"Successfully synced wellness {wellness_id} to {len(readings)} readings")

        except Exception as e:
            await db.rollback()
            duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000

            # Record failure
            await SyncMonitor.record_sync_failure(
                db=db,
                operation_type=SyncOperationType.WELLNESS_TO_READINGS,
                tenant_id=tenant_id,
                source_id=wellness_id,
                error_message=str(e),
                duration_ms=duration_ms,
            )
            await db.commit()

            logger.error(f"Failed to sync wellness {wellness_id}: {str(e)}")
            raise

    async def _process_session_sync(
        self,
        db: AsyncSession,
        job: Dict,
    ) -> None:
        """
        Process a training session sync job.

        Args:
            db: Database session
            job: Job data dict
        """
        start_time = datetime.utcnow()
        session_id = job["session_id"]
        tenant_id = job["tenant_id"]

        try:
            # Fetch training session
            from sqlalchemy import select
            stmt = select(TrainingSession).where(TrainingSession.id == session_id)
            result = await db.execute(stmt)
            training_session = result.scalar_one_or_none()

            if not training_session:
                raise ValueError(f"TrainingSession {session_id} not found")

            # Sync training session to session
            session = await self._execute_with_retry(
                SyncService.sync_training_session_to_session,
                db=db,
                training_session=training_session,
                tenant_id=tenant_id,
            )

            await db.commit()

            # Record success
            duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
            await SyncMonitor.record_sync_success(
                db=db,
                operation_type=SyncOperationType.SESSION_TO_SESSION,
                tenant_id=tenant_id,
                source_id=session_id,
                target_id=session.session_id,
                duration_ms=duration_ms,
            )
            await db.commit()

            logger.info(f"Successfully synced training session {session_id} to session {session.session_id}")

        except Exception as e:
            await db.rollback()
            duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000

            # Record failure
            await SyncMonitor.record_sync_failure(
                db=db,
                operation_type=SyncOperationType.SESSION_TO_SESSION,
                tenant_id=tenant_id,
                source_id=session_id,
                error_message=str(e),
                duration_ms=duration_ms,
            )
            await db.commit()

            logger.error(f"Failed to sync training session {session_id}: {str(e)}")
            raise

    async def _process_import_job(
        self,
        db: AsyncSession,
        job: Dict,
    ) -> None:
        """
        Process a data import job (CSV parsing).

        Args:
            db: Database session
            job: Job data dict
        """
        import csv
        import io
        from sqlalchemy import select

        job_id = job["job_id"]
        organization_id = job["organization_id"]
        start_time = datetime.utcnow()

        try:
            # Fetch import job
            stmt = select(DataImportJob).where(DataImportJob.id == job_id)
            result = await db.execute(stmt)
            import_job = result.scalar_one_or_none()

            if not import_job:
                raise ValueError(f"Import job {job_id} not found")

            # Update status to RUNNING
            await IngestionService.update_job_status(
                db=db,
                job_id=job_id,
                status=ImportJobStatus.RUNNING,
            )
            await db.commit()

            logger.info(f"Processing import job {job_id} of type {import_job.job_type}")

            # Get file from storage
            storage_key = import_job.metadata_json.get("storage_key")
            if not storage_key:
                raise ValueError("No storage_key in metadata")

            # Download file from storage
            file_content = io.BytesIO()
            storage_service.download_file(storage_key, file_content)
            file_content.seek(0)

            # Parse CSV
            csv_content = file_content.read().decode("utf-8")
            csv_reader = csv.DictReader(io.StringIO(csv_content))

            rows_processed = 0
            rows_success = 0
            rows_failed = 0

            # Process rows based on job type
            if import_job.job_type == "csv_players":
                for row in csv_reader:
                    rows_processed += 1
                    try:
                        # Basic CSV player import (simplified)
                        # Expected columns: first_name, last_name, date_of_birth, role_primary
                        player = Player(
                            organization_id=organization_id,
                            first_name=row.get("first_name", ""),
                            last_name=row.get("last_name", ""),
                            date_of_birth=row.get("date_of_birth"),
                            role_primary=row.get("role_primary", "MF"),
                        )
                        db.add(player)
                        rows_success += 1
                    except Exception as row_error:
                        logger.warning(f"Failed to import row {rows_processed}: {row_error}")
                        rows_failed += 1

            elif import_job.job_type == "csv_wellness":
                # Similar pattern for wellness import
                logger.warning(f"CSV wellness import not yet implemented")
                rows_failed = rows_processed

            elif import_job.job_type == "csv_sessions":
                # Similar pattern for sessions import
                logger.warning(f"CSV sessions import not yet implemented")
                rows_failed = rows_processed

            elif import_job.job_type == "playermaker_xlsx":
                rows_processed, rows_success, rows_failed = await self._process_playermaker_xlsx(
                    db=db,
                    import_job=import_job,
                    organization_id=organization_id,
                    file_content=file_content,
                )

            else:
                raise ValueError(f"Unsupported job type: {import_job.job_type}")

            # Commit imported data
            await db.commit()

            # Update job status to DONE
            await IngestionService.update_job_status(
                db=db,
                job_id=job_id,
                status=ImportJobStatus.DONE,
                rows_processed=rows_processed,
                rows_success=rows_success,
                rows_failed=rows_failed,
            )
            await db.commit()

            duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
            logger.info(
                f"Successfully processed import job {job_id}: "
                f"{rows_success}/{rows_processed} rows imported in {duration_ms:.0f}ms"
            )

        except Exception as e:
            await db.rollback()

            # Update job status to FAILED
            await IngestionService.update_job_status(
                db=db,
                job_id=job_id,
                status=ImportJobStatus.FAILED,
                error_message=str(e)[:1000],  # Truncate to 1000 chars
            )
            await db.commit()

            logger.error(f"Failed to process import job {job_id}: {str(e)}")
            raise

    async def _process_playermaker_xlsx(
        self,
        db: AsyncSession,
        import_job,
        organization_id: UUID,
        file_content: io.BytesIO,
    ) -> tuple[int, int, int]:
        """
        Processa un import job di tipo playermaker_xlsx.

        Returns:
            (rows_processed, rows_success, rows_failed)
        """
        from sqlalchemy import select
        from app.models.team import Team
        from app.services.playermaker_parser import parse_playermaker_xlsx
        from app.services.playermaker_processor import PlayerMakerProcessor

        file_bytes = file_content.read()

        # Parse XLSX
        sessions = parse_playermaker_xlsx(file_bytes)
        if not sessions:
            logger.warning(f"PlayerMaker XLSX job {import_job.id}: nessuna sessione trovata")
            return 0, 0, 0

        # Determina team_id dalla metadata del job o dalla prima sessione
        team_id_str = (import_job.metadata_json or {}).get("team_id")
        if team_id_str:
            team_id = UUID(team_id_str)
        else:
            # Fallback: usa il primo team dell'organizzazione
            stmt = select(Team.id).where(
                Team.organization_id == organization_id
            ).limit(1)
            result = await db.execute(stmt)
            team_id = result.scalar_one_or_none()
            if not team_id:
                raise ValueError("Nessun team trovato per l'organizzazione")

        processor = PlayerMakerProcessor(
            db=db,
            organization_id=organization_id,
            team_id=team_id,
        )

        stats = await processor.process(sessions)
        logger.info(
            f"PlayerMaker import job {import_job.id} completato: "
            f"{stats['sessions_created']} sessioni create, "
            f"{stats['players_created']} giocatori creati, "
            f"{stats['metrics_written']} metriche scritte"
        )

        total = stats["rows_processed"] + stats["rows_failed"]
        return total, stats["rows_processed"], stats["rows_failed"]

    async def process_job(
        self,
        db: AsyncSession,
        job: Dict,
    ) -> None:
        """
        Process a single job from the queue.

        Args:
            db: Database session
            job: Job data dict
        """
        job_type = job["type"]

        if job_type == SyncOperationType.PLAYER_TO_ATHLETE:
            await self._process_player_sync(db, job)
        elif job_type == SyncOperationType.WELLNESS_TO_READINGS:
            await self._process_wellness_sync(db, job)
        elif job_type == SyncOperationType.SESSION_TO_SESSION:
            await self._process_session_sync(db, job)
        elif job_type == "IMPORT_JOB":
            await self._process_import_job(db, job)
        else:
            logger.warning(f"Unknown job type: {job_type}")

    async def start(
        self,
        get_db: Callable,
    ) -> None:
        """
        Start the background worker.

        Args:
            get_db: Async function that returns a database session
        """
        self.running = True
        logger.info("Sync worker started")

        while self.running:
            try:
                # Wait for job with timeout
                job = await asyncio.wait_for(self.queue.get(), timeout=1.0)

                # Get database session
                async for db in get_db():
                    try:
                        await self.process_job(db, job)
                    except Exception as e:
                        logger.error(f"Error processing job: {str(e)}")
                    finally:
                        self.queue.task_done()
                        break

            except asyncio.TimeoutError:
                # No job in queue, continue waiting
                continue
            except Exception as e:
                logger.error(f"Worker error: {str(e)}")
                await asyncio.sleep(1.0)

    async def stop(self) -> None:
        """Stop the background worker."""
        self.running = False
        logger.info("Sync worker stopped")

    async def wait_for_completion(self) -> None:
        """Wait for all jobs in the queue to complete."""
        await self.queue.join()

    def get_queue_size(self) -> int:
        """Get current queue size."""
        return self.queue.qsize()


# Global worker instance
_worker: Optional[SyncWorker] = None


def get_sync_worker() -> SyncWorker:
    """Get the global sync worker instance."""
    global _worker
    if _worker is None:
        _worker = SyncWorker()
    return _worker


async def enqueue_player_sync(player_id: UUID, tenant_id: UUID) -> None:
    """Convenience function to enqueue player sync."""
    worker = get_sync_worker()
    await worker.enqueue_player_sync(player_id, tenant_id)


async def enqueue_wellness_sync(wellness_id: UUID, tenant_id: UUID) -> None:
    """Convenience function to enqueue wellness sync."""
    worker = get_sync_worker()
    await worker.enqueue_wellness_sync(wellness_id, tenant_id)


async def enqueue_session_sync(session_id: UUID, tenant_id: UUID) -> None:
    """Convenience function to enqueue session sync."""
    worker = get_sync_worker()
    await worker.enqueue_session_sync(session_id, tenant_id)


async def enqueue_import_job(job_id: UUID, organization_id: UUID) -> None:
    """Convenience function to enqueue import job."""
    worker = get_sync_worker()
    await worker.enqueue_import_job(job_id, organization_id)
