from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.config import Settings
from db.session import DatabaseSessions, create_database_sessions


@dataclass(frozen=True, slots=True)
class DatabaseEngines:
    core: AsyncEngine
    identity: AsyncEngine


@dataclass(frozen=True, slots=True)
class DatabaseResources:
    engines: DatabaseEngines
    sessions: DatabaseSessions

    async def close(self) -> None:
        await self.engines.core.dispose()
        await self.engines.identity.dispose()


def create_database_engines(
    settings: Settings,
    *,
    engine_factory: Callable[..., AsyncEngine] = create_async_engine,
) -> DatabaseEngines:
    return DatabaseEngines(
        core=engine_factory(
            settings.database_url,
            pool_pre_ping=True,
            hide_parameters=True,
        ),
        identity=engine_factory(
            settings.restricted_database_url,
            pool_pre_ping=True,
            hide_parameters=True,
        ),
    )


def create_database_resources(settings: Settings) -> DatabaseResources:
    engines = create_database_engines(settings)
    return DatabaseResources(engines=engines, sessions=create_database_sessions(engines))
