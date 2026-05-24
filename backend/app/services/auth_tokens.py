"""Helpers to issue auth payloads consumed by web and mobile adapters."""

from __future__ import annotations

from app.config import settings
from app.models.organization import Organization
from app.models.user import User
from app.schemas.mobile import MobileAuthResponse, MobileOrganizationSummary, MobileUserSummary
from app.security import create_access_token, create_refresh_token


def build_access_claims(user: User) -> dict[str, str | list[str] | None]:
    return {
        "sub": str(user.id),
        "org_id": str(user.organization_id),
        "email": user.email,
        "role": user.role.value,
        "roles": [user.role.value],
    }


def issue_auth_tokens(user: User) -> tuple[str, str]:
    claims = build_access_claims(user)
    access_token = create_access_token(data=claims)
    refresh_token = create_refresh_token(
        data={
            "sub": str(user.id),
            "org_id": str(user.organization_id),
            "email": user.email,
            "role": user.role.value,
            "roles": [user.role.value],
        }
    )
    return access_token, refresh_token


def build_mobile_auth_response(user: User, organization: Organization) -> MobileAuthResponse:
    access_token, refresh_token = issue_auth_tokens(user)
    return MobileAuthResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.JWT_EXPIRES_MIN * 60,
        user=MobileUserSummary(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            role=user.role.value.lower(),
        ),
        organization=MobileOrganizationSummary(
            id=organization.id,
            name=organization.name,
            slug=organization.slug,
        ),
    )
