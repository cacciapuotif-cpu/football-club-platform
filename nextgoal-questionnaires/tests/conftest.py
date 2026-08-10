from dataclasses import dataclass
from typing import Any

import pytest

from app.config import Settings
from db.engine import DatabaseEngines


class FakeResult:
    def __init__(self, row: tuple[str, str]) -> None:
        self._row = row

    def one(self) -> tuple[str, str]:
        return self._row


class FakeConnection:
    def __init__(self, row: tuple[str, str], error: Exception | None = None) -> None:
        self.row = row
        self.error = error

    async def __aenter__(self) -> "FakeConnection":
        if self.error:
            raise self.error
        return self

    async def __aexit__(self, *args: Any) -> None:
        return None

    async def execute(self, _statement: Any) -> FakeResult:
        return FakeResult(self.row)


class FakeEngine:
    def __init__(self, role: str, *, error: Exception | None = None) -> None:
        self.role = role
        self.error = error
        self.disposed = False

    def connect(self) -> FakeConnection:
        return FakeConnection((self.role, "nextgoal_questionnaires"), self.error)

    async def dispose(self) -> None:
        self.disposed = True


@dataclass
class FakeResources:
    engines: DatabaseEngines
    sessions: Any = None

    async def close(self) -> None:
        await self.engines.core.dispose()
        await self.engines.identity.dispose()


@pytest.fixture
def settings() -> Settings:
    return Settings(
        database_url="postgresql+asyncpg://app_role:secret@postgres/core",
        restricted_database_url=(
            "postgresql+asyncpg://identity_service_role:secret@postgres/restricted"
        ),
        whatsapp_provider="disabled",
        staff_api_key="staff-test-key",
        staff_actor_id="staff-test-id",
        bff_read_api_key="bff-read-test-key",
        provisioning_api_key="provisioning-test-key",
        pipeline_version="test-v1",
    )


@pytest.fixture
def healthy_resources() -> FakeResources:
    return FakeResources(
        engines=DatabaseEngines(
            core=FakeEngine("app_role"),  # type: ignore[arg-type]
            identity=FakeEngine("identity_service_role"),  # type: ignore[arg-type]
        )
    )
