from __future__ import annotations

from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import ServicePrincipal, require_provisioner
from api.dependencies import get_core_session
from services.provisioning_service import upsert_provisioned_athlete

router = APIRouter(prefix="/internal/provisioning", tags=["provisioning"])


class AthleteProvisioningWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    athlete_id: UUID
    team_id: UUID
    birth_year: int = Field(ge=1950, le=date.today().year)
    active: bool


class AthleteProvisioningRead(AthleteProvisioningWrite):
    pass


@router.put(
    "/athletes/{athlete_id}",
    response_model=AthleteProvisioningRead,
    status_code=status.HTTP_200_OK,
)
async def provision_athlete(
    athlete_id: UUID,
    payload: AthleteProvisioningWrite,
    _principal: Annotated[ServicePrincipal, Depends(require_provisioner)],
    session: Annotated[AsyncSession, Depends(get_core_session)],
) -> AthleteProvisioningRead:
    if athlete_id != payload.athlete_id:
        raise HTTPException(status_code=409, detail="athlete_id mismatch")
    result = await upsert_provisioned_athlete(
        session,
        athlete_id=athlete_id,
        team_id=payload.team_id,
        birth_year=payload.birth_year,
        active=payload.active,
    )
    return AthleteProvisioningRead.model_validate(result, from_attributes=True)
