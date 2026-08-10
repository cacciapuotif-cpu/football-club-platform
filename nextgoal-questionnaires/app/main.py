from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.router import api_router
from app.config import Settings, get_settings
from db.engine import DatabaseResources, create_database_resources


def create_app(
    *,
    settings: Settings | None = None,
    resources: DatabaseResources | None = None,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        application.state.settings = settings or get_settings()
        owns_resources = resources is None
        application.state.database = resources or create_database_resources(
            application.state.settings
        )
        try:
            yield
        finally:
            if owns_resources:
                await application.state.database.close()

    application = FastAPI(
        title="NextGoal Questionnaires",
        version="0.1.0",
        lifespan=lifespan,
    )
    application.include_router(api_router)
    return application


app = create_app()
