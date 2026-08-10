from collections.abc import AsyncIterator

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from db.engine import DatabaseResources


def get_database_resources(request: Request) -> DatabaseResources:
    return request.app.state.database


async def get_core_session(
    resources: DatabaseResources = Depends(get_database_resources),
) -> AsyncIterator[AsyncSession]:
    async with resources.sessions.core() as session:
        async with session.begin():
            yield session


async def get_identity_session(
    resources: DatabaseResources = Depends(get_database_resources),
) -> AsyncIterator[AsyncSession]:
    async with resources.sessions.identity() as session:
        async with session.begin():
            yield session
