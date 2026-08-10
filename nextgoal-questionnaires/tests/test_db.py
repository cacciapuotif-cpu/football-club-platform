from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from db.engine import DatabaseEngines, DatabaseResources, create_database_engines
from db.session import core_session, create_database_sessions, identity_session


def test_create_database_engines_uses_two_distinct_urls(settings) -> None:
    factory = MagicMock(side_effect=[MagicMock(name="core"), MagicMock(name="identity")])

    engines = create_database_engines(settings, engine_factory=factory)

    assert engines.core is not engines.identity
    assert factory.call_args_list[0].args[0] == settings.database_url
    assert factory.call_args_list[1].args[0] == settings.restricted_database_url
    assert all(
        call.kwargs == {"pool_pre_ping": True, "hide_parameters": True}
        for call in factory.call_args_list
    )


def test_create_database_sessions_binds_each_engine() -> None:
    engines = DatabaseEngines(core=MagicMock(), identity=MagicMock())
    core_factory = MagicMock(name="core_session_factory")
    identity_factory = MagicMock(name="identity_session_factory")

    with patch(
        "db.session.async_sessionmaker",
        side_effect=[core_factory, identity_factory],
    ) as sessionmaker:
        sessions = create_database_sessions(engines)

    assert sessions.core is core_factory
    assert sessions.identity is identity_factory
    assert sessionmaker.call_args_list[0].args[0] is engines.core
    assert sessionmaker.call_args_list[1].args[0] is engines.identity


@pytest.mark.asyncio
async def test_database_resources_closes_both_engines() -> None:
    core = MagicMock()
    core.dispose = AsyncMock()
    identity = MagicMock()
    identity.dispose = AsyncMock()
    resources = DatabaseResources(
        engines=DatabaseEngines(core=core, identity=identity),  # type: ignore[arg-type]
        sessions=MagicMock(),
    )

    await resources.close()

    core.dispose.assert_awaited_once_with()
    identity.dispose.assert_awaited_once_with()


@pytest.mark.asyncio
@pytest.mark.parametrize("session_context", [core_session, identity_session])
async def test_session_context_yields_and_closes_session(session_context) -> None:
    session = MagicMock()
    session.__aenter__ = AsyncMock(return_value=session)
    session.__aexit__ = AsyncMock(return_value=None)
    factory = MagicMock(return_value=session)
    sessions = MagicMock(core=factory, identity=factory)

    async with session_context(sessions) as yielded:
        assert yielded is session

    session.__aexit__.assert_awaited_once()
