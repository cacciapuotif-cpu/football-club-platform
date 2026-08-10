import asyncio
from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from db.engine import DatabaseEngines


@dataclass(frozen=True, slots=True)
class DatabaseStatus:
    status: str
    role: str | None = None
    database: str | None = None


async def _check_engine(engine: AsyncEngine) -> DatabaseStatus:
    try:
        async with engine.connect() as connection:
            row = (await connection.execute(text("SELECT current_user, current_database()"))).one()
        return DatabaseStatus(status="ok", role=str(row[0]), database=str(row[1]))
    except Exception:
        return DatabaseStatus(status="unavailable")


async def check_database_connections(engines: DatabaseEngines) -> dict[str, DatabaseStatus]:
    core, identity = await asyncio.gather(
        _check_engine(engines.core),
        _check_engine(engines.identity),
    )
    return {"core": core, "identity": identity}
