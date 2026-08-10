import pytest

from db.engine import DatabaseEngines
from services.health import check_database_connections
from tests.conftest import FakeEngine


@pytest.mark.asyncio
async def test_health_service_checks_both_roles() -> None:
    engines = DatabaseEngines(
        core=FakeEngine("app_role"),  # type: ignore[arg-type]
        identity=FakeEngine("identity_service_role"),  # type: ignore[arg-type]
    )

    result = await check_database_connections(engines)

    assert result["core"].status == "ok"
    assert result["core"].role == "app_role"
    assert result["identity"].status == "ok"
    assert result["identity"].role == "identity_service_role"


@pytest.mark.asyncio
async def test_health_service_sanitizes_connection_errors() -> None:
    engines = DatabaseEngines(
        core=FakeEngine("app_role"),  # type: ignore[arg-type]
        identity=FakeEngine(
            "identity_service_role",
            error=RuntimeError("password=must-not-leak"),
        ),  # type: ignore[arg-type]
    )

    result = await check_database_connections(engines)

    assert result["identity"].status == "unavailable"
    assert result["identity"].role is None
