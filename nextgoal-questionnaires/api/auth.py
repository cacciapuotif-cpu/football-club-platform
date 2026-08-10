import secrets
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import Settings

bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True, slots=True)
class StaffPrincipal:
    actor_id: str


@dataclass(frozen=True, slots=True)
class ServicePrincipal:
    scope: str


def get_runtime_settings(request: Request) -> Settings:
    return request.app.state.settings


def require_staff(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    settings: Annotated[Settings, Depends(get_runtime_settings)],
    x_staff_actor_id: Annotated[str | None, Header()] = None,
) -> StaffPrincipal:
    expected = settings.staff_api_key.get_secret_value()
    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
        or not secrets.compare_digest(credentials.credentials, expected)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="staff authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    actor_id = (x_staff_actor_id or settings.staff_actor_id).strip()
    if not actor_id or len(actor_id) > 200 or any(ord(char) < 32 for char in actor_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="invalid staff actor identifier",
        )
    return StaffPrincipal(actor_id=actor_id)


def _require_service_token(
    credentials: HTTPAuthorizationCredentials | None,
    expected_secret: str | None,
    scope: str,
) -> ServicePrincipal:
    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
        or expected_secret is None
        or not secrets.compare_digest(credentials.credentials, expected_secret)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="service authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return ServicePrincipal(scope=scope)


def require_bff_reader(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    settings: Annotated[Settings, Depends(get_runtime_settings)],
    x_staff_actor_id: Annotated[str | None, Header()] = None,
) -> StaffPrincipal:
    """Authenticate the read-only BFF and preserve the real staff actor for audit."""

    expected = (
        settings.bff_read_api_key.get_secret_value()
        if settings.bff_read_api_key
        else None
    )
    _require_service_token(credentials, expected, "bff:read")
    actor_id = (x_staff_actor_id or "").strip()
    if not actor_id or len(actor_id) > 200 or any(ord(char) < 32 for char in actor_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="invalid staff actor identifier",
        )
    return StaffPrincipal(actor_id=actor_id)


def require_provisioner(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    settings: Annotated[Settings, Depends(get_runtime_settings)],
) -> ServicePrincipal:
    expected = (
        settings.provisioning_api_key.get_secret_value()
        if settings.provisioning_api_key
        else None
    )
    return _require_service_token(credentials, expected, "athletes:provision")
