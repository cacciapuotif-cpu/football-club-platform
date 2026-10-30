"""Authentication router - login, signup, refresh token."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, SecretStr
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.config import settings
from app.database import get_session
from app.dependencies import get_current_user
from app.models.organization import Organization
from app.models.user import User, UserRole
from app.schemas.mobile import MobileRefreshRequest
from app.services.auth_tokens import issue_auth_tokens
from app.security import get_password_hash, verify_password

router = APIRouter()


class SignupRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    organization_name: str
    organization_slug: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user_id: str
    role: str
    must_change_password: bool = False


def _build_token_response(user: User) -> TokenResponse:
    access_token, refresh_token = issue_auth_tokens(user)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user_id=str(user.id),
        role=user.role.value,
        must_change_password=user.must_change_password,
    )


@router.post("/signup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def signup(request: SignupRequest, session: Annotated[AsyncSession, Depends(get_session)]):
    """
    Signup new organization owner.
    Creates organization + owner user.
    """
    # Check if email exists
    result = await session.execute(select(User).where(User.email == request.email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

    # Check if org slug exists
    result = await session.execute(select(Organization).where(Organization.slug == request.organization_slug))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Organization slug already taken")

    # Create organization
    org = Organization(name=request.organization_name, slug=request.organization_slug)
    session.add(org)
    await session.flush()

    # Create owner user
    user = User(
        email=request.email,
        hashed_password=get_password_hash(request.password),
        full_name=request.full_name,
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        organization_id=org.id,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)

    # Generate tokens
    return _build_token_response(user)


@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest, session: Annotated[AsyncSession, Depends(get_session)]):
    """Login with email and password."""
    # Find user
    result = await session.execute(select(User).where(User.email == request.email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(request.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User account is inactive")

    # Generate tokens
    return _build_token_response(user)


@router.get("/me")
async def get_me(current_user: Annotated[User, Depends(get_current_user)]):
    """Get current user info."""
    return {
        "id": str(current_user.id),
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": current_user.role.value,
        "organization_id": str(current_user.organization_id),
        "must_change_password": current_user.must_change_password,
    }


class ChangePasswordRequest(BaseModel):
    current_password: SecretStr
    new_password: SecretStr


@router.post("/change-password", response_model=TokenResponse)
async def change_password(
    payload: ChangePasswordRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
):
    from app.services.admin_bootstrap import validate_password

    # Serialize concurrent changes; a second request must verify the new hash.
    result = await session.execute(
        select(User).where(User.id == current_user.id).with_for_update()
        .execution_options(populate_existing=True)
    )
    user = result.scalar_one()
    if not verify_password(payload.current_password.get_secret_value(), user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid current password")
    password = payload.new_password.get_secret_value()
    try:
        validate_password(password)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
    if verify_password(password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Choose a different password")
    user.hashed_password = get_password_hash(password)
    user.must_change_password = False
    user.auth_version += 1
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return _build_token_response(user)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(payload: MobileRefreshRequest, session: Annotated[AsyncSession, Depends(get_session)]):
    """Refresh access token using refresh token."""
    from app.security import decode_token

    token_payload = decode_token(payload.refresh_token)
    if token_payload.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    user_id = token_payload.get("sub")
    result = await session.execute(select(User).where(User.id == UUID(str(user_id))))
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")

    if token_payload.get("auth_version", 0) != user.auth_version:
        raise HTTPException(status_code=401, detail="Session revoked")

    return _build_token_response(user)
