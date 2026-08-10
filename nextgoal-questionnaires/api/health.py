from dataclasses import asdict
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from api.dependencies import get_database_resources
from db.engine import DatabaseResources
from services.health import check_database_connections

router = APIRouter(tags=["health"])


class DatabaseHealth(BaseModel):
    status: Literal["ok", "unavailable"]
    role: str | None = None
    database: str | None = None


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    databases: dict[str, DatabaseHealth]


@router.get("/health", response_model=None)
async def health(
    resources: Annotated[DatabaseResources, Depends(get_database_resources)],
) -> HealthResponse | JSONResponse:
    checks = await check_database_connections(resources.engines)
    payload = HealthResponse(
        status="ok" if all(item.status == "ok" for item in checks.values()) else "degraded",
        databases={name: DatabaseHealth(**asdict(item)) for name, item in checks.items()},
    )
    if payload.status == "degraded":
        return JSONResponse(status_code=503, content=payload.model_dump())
    return payload
