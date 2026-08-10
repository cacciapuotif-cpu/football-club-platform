from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

if TYPE_CHECKING:
    from db.engine import DatabaseEngines


@dataclass(frozen=True, slots=True)
class DatabaseSessions:
    core: async_sessionmaker[AsyncSession]
    identity: async_sessionmaker[AsyncSession]


def create_database_sessions(engines: "DatabaseEngines") -> DatabaseSessions:
    return DatabaseSessions(
        core=async_sessionmaker(engines.core, expire_on_commit=False),
        identity=async_sessionmaker(engines.identity, expire_on_commit=False),
    )


@asynccontextmanager
async def core_session(sessions: DatabaseSessions) -> AsyncIterator[AsyncSession]:
    async with sessions.core() as session:
        yield session


@asynccontextmanager
async def identity_session(sessions: DatabaseSessions) -> AsyncIterator[AsyncSession]:
    async with sessions.identity() as session:
        yield session
