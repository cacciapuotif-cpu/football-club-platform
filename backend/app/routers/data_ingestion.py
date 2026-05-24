"""Data Ingestion API router - CSV upload, XLSX PlayerMaker e job tracking."""

import logging
from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.database import get_session
from app.models.organization import Organization
from app.models.import_jobs import ImportJobType
from app.schemas.import_jobs import DataImportJobResponse
from app.services.ingestion_service import IngestionService

logger = logging.getLogger(__name__)

router = APIRouter()


async def get_demo_org_id(session: AsyncSession) -> UUID:
    """Get the first organization ID for demo purposes (no auth)."""
    result = await session.execute(select(Organization.id).limit(1))
    org_id = result.scalar_one_or_none()
    if not org_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No organization found. Please run seed script.",
        )
    return org_id


@router.post("/csv", response_model=DataImportJobResponse, status_code=status.HTTP_201_CREATED)
async def upload_csv(
    file: UploadFile = File(...),
    import_type: ImportJobType = Query(..., description="Type of CSV import"),
    session: Annotated[AsyncSession, Depends(get_session)] = None,
):
    """
    Upload CSV file for data import.

    Supported import_type values:
    - csv_players: Import players
    - csv_sessions: Import training sessions
    - csv_wellness: Import wellness data
    - csv_training_metrics: Import training metrics
    - csv_match_metrics: Import match metrics

    The file will be uploaded to storage (S3/MinIO or local) and a job
    will be created with status=PENDING. A background worker will process
    the job asynchronously.

    Returns:
        DataImportJobResponse with job details
    """
    # Validate file type
    if not file.filename.endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only CSV files are supported",
        )

    # Validate import type
    valid_csv_types = [
        ImportJobType.CSV_PLAYERS,
        ImportJobType.CSV_SESSIONS,
        ImportJobType.CSV_WELLNESS,
        ImportJobType.CSV_TRAINING_METRICS,
        ImportJobType.CSV_MATCH_METRICS,
    ]
    if import_type not in valid_csv_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid import_type. Must be one of: {[t.value for t in valid_csv_types]}",
        )

    # Get organization ID (demo mode, no auth)
    org_id = await get_demo_org_id(session)

    try:
        # Create import job
        job = await IngestionService.create_csv_import_job(
            db=session,
            file=file.file,
            filename=file.filename,
            import_type=import_type,
            organization_id=org_id,
            user_id=None,  # TODO: Get from auth when implemented
            content_type=file.content_type or "text/csv",
        )

        await session.commit()
        await session.refresh(job)

        logger.info(f"CSV upload successful: job_id={job.id}, type={import_type.value}")
        return job

    except Exception as e:
        logger.error(f"Failed to create import job: {e}")
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload CSV: {str(e)}",
        )


@router.get("/jobs", response_model=list[DataImportJobResponse])
async def list_import_jobs(
    session: Annotated[AsyncSession, Depends(get_session)],
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of jobs to return"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
):
    """
    List all import jobs for the organization.

    Jobs are returned in descending order by created_at (most recent first).

    Query parameters:
    - limit: Maximum number of results (default: 100, max: 1000)
    - offset: Pagination offset (default: 0)

    Returns:
        List of DataImportJobResponse
    """
    # Get organization ID (demo mode, no auth)
    org_id = await get_demo_org_id(session)

    try:
        jobs = await IngestionService.list_jobs_for_org(
            db=session,
            organization_id=org_id,
            limit=limit,
            offset=offset,
        )

        logger.info(f"Retrieved {len(jobs)} import jobs for org {org_id}")
        return jobs

    except Exception as e:
        logger.error(f"Failed to list import jobs: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve import jobs: {str(e)}",
        )


@router.get("/jobs/{job_id}", response_model=DataImportJobResponse)
async def get_import_job(
    job_id: UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
):
    """
    Get details of a specific import job.

    Returns:
        DataImportJobResponse with job details

    Raises:
        404: Job not found
    """
    # Get organization ID (demo mode, no auth)
    org_id = await get_demo_org_id(session)

    try:
        job = await IngestionService.get_job_by_id(
            db=session,
            job_id=job_id,
            organization_id=org_id,
        )

        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Import job {job_id} not found",
            )

        return job

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get import job {job_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve import job: {str(e)}",
        )


@router.post(
    "/playermaker",
    response_model=DataImportJobResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Import PlayerMaker XLSX",
    description=(
        "Carica un file XLSX esportato da dashboard.playermaker.co.uk. "
        "Il file viene uploadato in storage e processato in background dal worker. "
        "Supporta tutti i team (Primo Team, U19, U17, U16, U15, U14, Academy). "
        "I dati vengono inseriti in modo idempotente: upload ripetuti non duplicano i dati."
    ),
)
async def upload_playermaker_xlsx(
    file: UploadFile = File(..., description="File XLSX esportato da PlayerMaker"),
    team_id: Optional[UUID] = Form(None, description="UUID del team (opzionale, default: primo team dell'org)"),
    session: Annotated[AsyncSession, Depends(get_session)] = None,
):
    """
    Import PlayerMaker XLSX.

    Endpoint dedicato per i file XLSX esportati dalla piattaforma PlayerMaker.
    Accetta file .xlsx con il formato standard PlayerMaker (175 colonne, header a riga 7).

    Il job viene creato con status=PENDING e processato in background.
    Le 175 metriche PlayerMaker vengono mappate nelle tabelle:
    - training_sessions (dati sessione aggregati)
    - players (anagrafica da sensore)
    - wellness_readings (metriche EAV: tecnico, fisico avanzato, biomeccanica)
    - session_participation (partecipazione per atleta)

    Returns:
        DataImportJobResponse con job_id per monitoraggio
    """
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Solo file .xlsx sono supportati per l'import PlayerMaker",
        )

    org_id = await get_demo_org_id(session)

    # Aggiunge team_id alla metadata se fornito
    extra_metadata: dict = {}
    if team_id:
        extra_metadata["team_id"] = str(team_id)

    try:
        job = await IngestionService.create_csv_import_job(
            db=session,
            file=file.file,
            filename=file.filename,
            import_type=ImportJobType.PLAYERMAKER_XLSX,
            organization_id=org_id,
            user_id=None,
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

        # Aggiorna metadata con team_id se presente
        if extra_metadata and job.metadata_json is not None:
            job.metadata_json = {**job.metadata_json, **extra_metadata}

        await session.commit()
        await session.refresh(job)

        logger.info(
            f"PlayerMaker XLSX upload: job_id={job.id}, file={file.filename}"
        )
        return job

    except Exception as e:
        logger.error(f"Errore upload PlayerMaker XLSX: {e}")
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Errore upload file: {str(e)}",
        )
