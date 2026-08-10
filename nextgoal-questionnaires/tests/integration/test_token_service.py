import asyncio
import logging
import os
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.config import Settings
from services.token_service import TokenContext, TokenService
from tests.integration.test_initial_migration import (
    _alembic,
    _connect,
    _create_athlete,
    _create_questionnaire,
    _require_database_environment,
)

pytestmark = pytest.mark.integration


@pytest.fixture(autouse=True)
def database_is_upgraded() -> None:
    _require_database_environment()
    _alembic("upgrade", "head")


@pytest_asyncio.fixture
async def token_database():
    engine = create_async_engine(
        os.environ["DATABASE_URL"],
        pool_pre_ping=True,
        hide_parameters=True,
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    yield engine, session_factory
    await engine.dispose()


def _settings(ttl_hours: int = 48) -> Settings:
    return Settings(
        database_url=os.environ["DATABASE_URL"],
        restricted_database_url=os.environ["RESTRICTED_DATABASE_URL"],
        token_ttl_hours=ttl_hours,
        whatsapp_provider="disabled",
        staff_api_key="integration-test-staff-key",
        staff_actor_id="integration-test-staff-id",
        pipeline_version="test",
    )


def _seed_target() -> tuple[UUID, UUID, date]:
    with _connect("DATABASE_URL") as connection:
        athlete_id = _create_athlete(connection, datetime.now(UTC).year - 25)
        questionnaire_id = _create_questionnaire(connection, "daily_wellness")
    return athlete_id, questionnaire_id, date.today()


async def _issue(token_database, target, *, settings: Settings | None = None) -> str:
    _, session_factory = token_database
    async with session_factory.begin() as session:
        return await TokenService(session, settings or _settings()).issue(*target)


async def _validate(token_database, token: str) -> TokenContext | None:
    _, session_factory = token_database
    async with session_factory() as session:
        return await TokenService(session, _settings()).validate(token)


@pytest.mark.asyncio
async def test_issue_validate_context_and_expiration(token_database) -> None:
    athlete_id, questionnaire_id, session_date = target = _seed_target()
    before_expiry = datetime.now(UTC) + timedelta(hours=48)
    token = await _issue(token_database, target)
    after_expiry = datetime.now(UTC) + timedelta(hours=48)

    assert len(token) == 64
    assert set(token) <= set("0123456789abcdef")
    assert await _validate(token_database, token) == TokenContext(
        athlete_id=athlete_id,
        questionnaire_id=questionnaire_id,
        session_date=session_date,
        session_id=None,
    )

    _, session_factory = token_database
    async with session_factory.begin() as session:
        expires_at = (
            await session.execute(
                text(
                    "SELECT expires_at FROM core.magic_link_token WHERE token = :token"
                ),
                {"token": token},
            )
        ).scalar_one()
        assert before_expiry <= expires_at <= after_expiry
        await session.execute(
            text(
                """
                UPDATE core.magic_link_token
                SET expires_at = now() - interval '1 second'
                WHERE token = :token
                """
            ),
            {"token": token},
        )

    assert await _validate(token_database, token) is None


@pytest.mark.asyncio
async def test_consume_once_is_true_then_false(token_database) -> None:
    token = await _issue(token_database, _seed_target())
    _, session_factory = token_database

    async with session_factory.begin() as session:
        assert await TokenService(session, _settings()).consume(token) is True
    async with session_factory.begin() as session:
        assert await TokenService(session, _settings()).consume(token) is False


@pytest.mark.asyncio
async def test_parallel_consume_has_exactly_one_winner(token_database) -> None:
    token = await _issue(token_database, _seed_target())
    _, session_factory = token_database

    async def consume_once() -> bool:
        async with session_factory.begin() as session:
            return await TokenService(session, _settings()).consume(token)

    results = await asyncio.gather(consume_once(), consume_once())

    assert sorted(results) == [False, True]


@pytest.mark.asyncio
async def test_reissue_invalidates_previous_open_token(token_database) -> None:
    target = _seed_target()
    first = await _issue(token_database, target)
    second = await _issue(token_database, target)

    assert first != second
    assert await _validate(token_database, first) is None
    assert await _validate(token_database, second) is not None


@pytest.mark.asyncio
async def test_logs_contain_only_token_suffix(token_database, caplog) -> None:
    with caplog.at_level(logging.DEBUG, logger="services.token_service"):
        token = await _issue(token_database, _seed_target())
        assert await _validate(token_database, token) is not None
        _, session_factory = token_database
        async with session_factory.begin() as session:
            assert await TokenService(session, _settings()).consume(token) is True

    messages = "\n".join(record.getMessage() for record in caplog.records)
    assert token not in messages
    assert token[-6:] in messages
