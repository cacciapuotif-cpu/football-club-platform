"""
Ingestion Service - Data import and CSV processing for Data Hub.

Handles:
- CSV file uploads
- Job creation and tracking
- Storage integration
- Worker queue integration
"""

import logging
from datetime import datetime
from typing import BinaryIO, Optional
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.import_jobs import DataImportJob, ImportJobType, ImportJobStatus
from app.services.storage import storage_service

logger = logging.getLogger(__name__)


class IngestionService:
    """Service for data ingestion and import job management."""

    @staticmethod
    async def create_csv_import_job(
        db: AsyncSession,
        file: BinaryIO,
        filename: str,
        import_type: ImportJobType,
        organization_id: UUID,
        user_id: Optional[UUID] = None,
        content_type: str = "text/csv",
    ) -> DataImportJob:
        """
        Create a new CSV import job.

        Uploads the file to storage and creates a job record.

        Args:
            db: Database session
            file: File object (BinaryIO)
            filename: Original filename
            import_type: Type of import (csv_players, csv_sessions, etc.)
            organization_id: Organization UUID (multi-tenant)
            user_id: Optional user who created the job
            content_type: MIME type (default: text/csv)

        Returns:
            DataImportJob object with status=PENDING
        """
        # Generate unique storage key
        job_id = uuid4()
        storage_key = f"imports/{organization_id}/{job_id}/{filename}"

        # Upload file to storage (S3/MinIO or local)
        logger.info(f"Uploading import file: {filename} for org {organization_id}")
        file_url = storage_service.upload_file(
            file=file,
            key=storage_key,
            content_type=content_type,
            metadata={
                "organization_id": str(organization_id),
                "import_type": import_type.value,
                "filename": filename,
            },
        )

        # Create job record
        job = DataImportJob(
            id=job_id,
            organization_id=organization_id,
            job_type=import_type,
            status=ImportJobStatus.PENDING,
            metadata_json={
                "file_url": file_url,
                "filename": filename,
                "storage_key": storage_key,
                "uploaded_at": datetime.utcnow().isoformat(),
            },
            created_by_user_id=user_id,
        )

        db.add(job)
        await db.flush()

        logger.info(f"Created import job {job.id} for {import_type.value}")

        # Enqueue job to worker for async processing
        try:
            from app.workers.sync_worker import enqueue_import_job
            await enqueue_import_job(job.id, organization_id)
            logger.info(f"Enqueued import job {job.id} to worker")
        except Exception as e:
            logger.warning(f"Failed to enqueue job to worker (will be pending): {e}")
            # Job remains in PENDING status, can be picked up manually or by scheduler

        return job

    @staticmethod
    async def list_jobs_for_org(
        db: AsyncSession,
        organization_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> list[DataImportJob]:
        """
        List import jobs for an organization.

        Args:
            db: Database session
            organization_id: Organization UUID
            limit: Maximum number of results
            offset: Pagination offset

        Returns:
            List of DataImportJob objects, ordered by created_at desc
        """
        stmt = (
            select(DataImportJob)
            .where(DataImportJob.organization_id == organization_id)
            .order_by(DataImportJob.created_at.desc())
            .limit(limit)
            .offset(offset)
        )

        result = await db.execute(stmt)
        jobs = result.scalars().all()

        logger.info(f"Retrieved {len(jobs)} import jobs for org {organization_id}")
        return list(jobs)

    @staticmethod
    async def get_job_by_id(
        db: AsyncSession,
        job_id: UUID,
        organization_id: UUID,
    ) -> Optional[DataImportJob]:
        """
        Get a specific import job by ID.

        Args:
            db: Database session
            job_id: Job UUID
            organization_id: Organization UUID (for RLS/security)

        Returns:
            DataImportJob or None if not found
        """
        stmt = select(DataImportJob).where(
            DataImportJob.id == job_id,
            DataImportJob.organization_id == organization_id,
        )

        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def update_job_status(
        db: AsyncSession,
        job_id: UUID,
        status: ImportJobStatus,
        error_message: Optional[str] = None,
        rows_processed: Optional[int] = None,
        rows_success: Optional[int] = None,
        rows_failed: Optional[int] = None,
    ) -> Optional[DataImportJob]:
        """
        Update job status and stats.

        Args:
            db: Database session
            job_id: Job UUID
            status: New status
            error_message: Optional error message (for FAILED status)
            rows_processed: Total rows processed
            rows_success: Successful rows
            rows_failed: Failed rows

        Returns:
            Updated DataImportJob or None if not found
        """
        stmt = select(DataImportJob).where(DataImportJob.id == job_id)
        result = await db.execute(stmt)
        job = result.scalar_one_or_none()

        if not job:
            logger.warning(f"Job {job_id} not found for status update")
            return None

        job.status = status

        if status == ImportJobStatus.RUNNING and job.started_at is None:
            job.started_at = datetime.utcnow()

        if status in (ImportJobStatus.DONE, ImportJobStatus.FAILED):
            job.finished_at = datetime.utcnow()

        if error_message:
            job.error_message = error_message

        if rows_processed is not None:
            job.rows_processed = rows_processed

        if rows_success is not None:
            job.rows_success = rows_success

        if rows_failed is not None:
            job.rows_failed = rows_failed

        await db.flush()

        logger.info(f"Updated job {job_id} to status {status.value}")
        return job


# Convenience function (follows project pattern)
async def create_csv_import_job(*args, **kwargs):
    """Convenience function for creating CSV import jobs."""
    return await IngestionService.create_csv_import_job(*args, **kwargs)


async def list_jobs_for_org(*args, **kwargs):
    """Convenience function for listing jobs."""
    return await IngestionService.list_jobs_for_org(*args, **kwargs)
