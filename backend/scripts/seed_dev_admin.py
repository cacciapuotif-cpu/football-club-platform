"""Idempotent dev admin seed for the Crema 1908 tenant."""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.database import get_session_context  # noqa: E402
from app.models.organization import Organization  # noqa: E402
from app.models.user import User, UserRole  # noqa: E402
from app.security import get_password_hash  # noqa: E402


def _load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


_load_env_file(ROOT / ".env")

REQUIRED_ENV = (
    "NEXTGOAL_DEV_ADMIN_EMAIL",
    "NEXTGOAL_DEV_ADMIN_PASSWORD",
)


def _require_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


async def seed_dev_admin() -> None:
    missing = [name for name in REQUIRED_ENV if not os.getenv(name, "").strip()]
    if missing:
        raise RuntimeError("Missing required environment variables: " + ", ".join(missing))

    org_name = os.getenv("NEXTGOAL_DEV_ORG_NAME", "Crema 1908").strip() or "Crema 1908"
    org_slug = os.getenv("NEXTGOAL_DEV_ORG_SLUG", "crema-1908").strip() or "crema-1908"
    admin_email = _require_env("NEXTGOAL_DEV_ADMIN_EMAIL").lower()
    admin_password = _require_env("NEXTGOAL_DEV_ADMIN_PASSWORD")
    admin_full_name = os.getenv("NEXTGOAL_DEV_ADMIN_FULL_NAME", "Admin Crema 1908").strip() or "Admin Crema 1908"

    async with get_session_context() as session:
        org_result = await session.execute(
            select(Organization).where(
                (Organization.slug == org_slug) | (Organization.name == org_name)
            )
        )
        org = org_result.scalars().first()
        if org is None:
            org = Organization(name=org_name, slug=org_slug, is_active=True, locale="it-IT", timezone="Europe/Rome")
            session.add(org)
            await session.flush()
        else:
            org.name = org_name
            org.is_active = True
            session.add(org)

        user_result = await session.execute(select(User).where(User.email == admin_email))
        user = user_result.scalar_one_or_none()
        hashed_password = get_password_hash(admin_password)
        if user is None:
            user = User(
                email=admin_email,
                hashed_password=hashed_password,
                full_name=admin_full_name,
                role=UserRole.ADMIN,
                is_active=True,
                is_verified=True,
                organization_id=org.id,
            )
        else:
            user.hashed_password = hashed_password
            user.full_name = admin_full_name
            user.role = UserRole.ADMIN
            user.is_active = True
            user.is_verified = True
            user.organization_id = org.id
        session.add(user)

    print("dev admin seed ok")


if __name__ == "__main__":
    asyncio.run(seed_dev_admin())
