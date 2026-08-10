from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import StaffPrincipal, require_staff
from api.dependencies import get_core_session
from models.consent import Consent, ConsentType
from services.consent_service import (
    ConsentConflictError,
    ConsentService,
    ConsentStatus,
)

router = APIRouter(prefix="/athletes/{athlete_id}/consent", tags=["consent"])


class ConsentGrantRequest(BaseModel):
    type: ConsentType
    version: str = Field(min_length=1)


class ConsentWithdrawRequest(BaseModel):
    type: ConsentType


class ConsentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    consent_id: UUID
    athlete_id: UUID
    type: ConsentType
    version: str
    granted_at: datetime
    withdrawn_at: datetime | None


class ConsentStatusResponse(BaseModel):
    processing: bool
    art9: bool
    guardian: bool


def get_consent_service(
    session: Annotated[AsyncSession, Depends(get_core_session)],
) -> ConsentService:
    return ConsentService(session)


@router.post("", response_model=ConsentResponse)
async def grant_consent(
    athlete_id: UUID,
    body: ConsentGrantRequest,
    _staff: Annotated[StaffPrincipal, Depends(require_staff)],
    service: Annotated[ConsentService, Depends(get_consent_service)],
) -> Consent:
    try:
        return await service.grant(athlete_id, body.type, body.version)
    except ConsentConflictError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error


@router.post("/withdraw", status_code=status.HTTP_204_NO_CONTENT)
async def withdraw_consent(
    athlete_id: UUID,
    body: ConsentWithdrawRequest,
    _staff: Annotated[StaffPrincipal, Depends(require_staff)],
    service: Annotated[ConsentService, Depends(get_consent_service)],
) -> Response:
    await service.withdraw(athlete_id, body.type)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/status", response_model=ConsentStatusResponse)
async def consent_status(
    athlete_id: UUID,
    _staff: Annotated[StaffPrincipal, Depends(require_staff)],
    service: Annotated[ConsentService, Depends(get_consent_service)],
) -> ConsentStatus:
    return await service.status(athlete_id)
