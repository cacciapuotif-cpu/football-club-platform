"""Auth recovery tests use an isolated ASGI router and no live database writes."""
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.database import get_session
from app.dependencies import get_current_user
from app.models.user import User, UserRole
from app.routers.auth import router
from app.security import get_password_hash
from app.services.admin_bootstrap import seed_admin


def make_user():
    return User(id=uuid4(), email="admin@crema1908.it", full_name="Test Admin",
                role=UserRole.ADMIN, organization_id=uuid4(),
                hashed_password=get_password_hash("Temporary-Password-982!"),
                must_change_password=True, auth_version=1)


def result(value):
    return SimpleNamespace(scalar_one_or_none=lambda: value, scalar_one=lambda: value)


@pytest.mark.asyncio
async def test_bootstrap_preserves_existing_credentials_and_tenant():
    user = make_user()
    session = AsyncMock()
    session.execute.side_effect = [None, result(SimpleNamespace(id=user.organization_id)), result(user)]
    old_hash = user.hashed_password
    assert await seed_admin(session, "unused") == "unchanged"
    assert user.hashed_password == old_hash
    assert user.auth_version == 1
    session.execute.side_effect = [None, result(SimpleNamespace(id=uuid4())), result(user)]
    with pytest.raises(RuntimeError, match="tenant mismatch"):
        await seed_admin(session, "unused")


@pytest.mark.asyncio
async def test_bootstrap_missing_tenant_fails_closed():
    session = AsyncMock()
    session.execute.side_effect = [None, result(None)]
    with pytest.raises(RuntimeError, match="tenant missing"):
        await seed_admin(session, "unused")


def test_temporary_access_change_and_revocation():
    user = make_user()
    session = AsyncMock()
    session.add = lambda obj: None
    session.execute.return_value = result(user)
    app = FastAPI()
    app.include_router(router, prefix="/api/v1/auth")

    @app.get("/api/v1/protected")
    async def protected(user=Depends(get_current_user)):
        return {"ok": True}

    async def override_session():
        yield session
    app.dependency_overrides[get_session] = override_session
    with patch("app.dependencies.settings.SKIP_AUTH", False), TestClient(app) as client:
        login = client.post("/api/v1/auth/login", json={"email": user.email, "password": "Temporary-Password-982!"})
        assert login.status_code == 200
        payload = login.json()
        assert payload["must_change_password"] is True
        headers = {"Authorization": "Bearer " + payload["access_token"]}
        assert client.get("/api/v1/protected", headers=headers).status_code == 403
        assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
        refresh_headers = {"Authorization": "Bearer " + payload["refresh_token"]}
        assert client.get("/api/v1/auth/me", headers=refresh_headers).status_code == 401
        bad = client.post("/api/v1/auth/change-password", headers=headers,
                          json={"current_password": "Temporary-Password-982!", "new_password": "short"})
        assert bad.status_code == 400
        changed = client.post("/api/v1/auth/change-password", headers=headers,
                              json={"current_password": "Temporary-Password-982!", "new_password": "Changed-Password-983!"})
        assert changed.status_code == 200
        assert changed.json()["must_change_password"] is False
        assert client.get("/api/v1/protected", headers=headers).status_code == 401
        assert client.post("/api/v1/auth/refresh", json={"refresh_token": payload["refresh_token"]}).status_code == 401
        new_headers = {"Authorization": "Bearer " + changed.json()["access_token"]}
        assert client.get("/api/v1/protected", headers=new_headers).status_code == 200
        assert client.post("/api/v1/auth/login", json={"email": user.email, "password": "Temporary-Password-982!"}).status_code == 401
