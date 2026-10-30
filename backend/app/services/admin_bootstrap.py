"""Crema recovery account: hash-only secret, serialized, insert-only bootstrap."""
import json
import logging
import os
from pathlib import Path

from sqlalchemy import select, text

from app.database import get_session_context
from app.models.organization import Organization
from app.models.user import User, UserRole

EMAIL = "admin@crema1908.it"
SLUG = "crema-1908"
logger = logging.getLogger(__name__)


def validate_password(password: str) -> None:
    if (len(password) < 16 or len(password.encode()) > 72
            or not any(c.isupper() for c in password)
            or not any(c.islower() for c in password)
            or not any(c.isdigit() for c in password)
            or not any(not c.isalnum() for c in password)):
        raise ValueError("Use 16+ characters, uppercase, lowercase, number and symbol (max 72 bytes)")


async def seed_admin(session, hashed_password: str, *, reset: bool = False) -> str:
    # PostgreSQL transaction lock covers multiple workers/startups and resets.
    await session.execute(text("SELECT pg_advisory_xact_lock(19081908)"))
    org = (await session.execute(select(Organization).where(Organization.slug == SLUG))).scalar_one_or_none()
    if org is None:
        raise RuntimeError("Crema tenant missing: restore/audit organization data before admin bootstrap")
    user = (await session.execute(select(User).where(User.email == EMAIL))).scalar_one_or_none()
    if user is not None:
        if user.organization_id != org.id:
            raise RuntimeError("Admin tenant mismatch: manual reconciliation required")
        if not reset:
            if not user.is_active or user.role not in (UserRole.ADMIN, UserRole.OWNER):
                raise RuntimeError("Recovery admin inactive or not privileged: explicit reset required")
            return "unchanged"
        user.hashed_password = hashed_password
        user.auth_version += 1
        action = "reset"
    else:
        user = User(email=EMAIL, full_name="Admin Crema 1908", organization_id=org.id,
                    hashed_password=hashed_password, role=UserRole.ADMIN)
        action = "created"
    user.role = UserRole.ADMIN
    user.is_active = True
    user.is_verified = True
    user.must_change_password = True
    user.failed_login_attempts = 0
    user.locked_until = None
    session.add(user)
    return action


async def bootstrap_admin() -> None:
    secret_path = os.getenv("NEXTGOAL_ADMIN_BOOTSTRAP_FILE")
    if not secret_path:
        return
    secret = json.loads(Path(secret_path).read_text())
    hashed = secret["hashed_password"]
    if not isinstance(hashed, str) or not hashed.startswith(("$2b$", "$2a$")) or len(hashed) != 60:
        raise RuntimeError("Invalid recovery password hash")
    async with get_session_context() as session:
        action = await seed_admin(session, hashed)
    if action == "created":
        logger.warning("Recovery admin was missing and has been recreated; audit restored data before pilot")
    logger.info("Crema admin bootstrap: %s", action)
