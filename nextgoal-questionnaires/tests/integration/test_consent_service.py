import os
from datetime import UTC, date, datetime

import pytest
import pytest_asyncio
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from models.consent import Consent, ConsentType
from services.consent_service import ConsentError, ConsentService, ConsentStatus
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
async def service_session():
    engine = create_async_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        async with session.begin():
            yield session
    await engine.dispose()


def _seed_athlete(birth_year: int):
    with _connect("DATABASE_URL") as connection:
        return _create_athlete(connection, birth_year)


@pytest.mark.asyncio
async def test_adult_processing_and_art9_pass_require_consent(service_session) -> None:
    athlete_id = _seed_athlete(datetime.now(UTC).year - 25)
    service = ConsentService(service_session)

    await service.grant(athlete_id, ConsentType.PROCESSING, "v1")
    await service.grant(athlete_id, ConsentType.ART9_SPECIAL, "v1")

    await service.require_consent(athlete_id)
    assert await service.status(athlete_id) == ConsentStatus(
        processing=True,
        art9=True,
        guardian=False,
    )


@pytest.mark.asyncio
async def test_minor_requires_guardian_then_passes(service_session) -> None:
    athlete_id = _seed_athlete(datetime.now(UTC).year - 12)
    service = ConsentService(service_session)
    await service.grant(athlete_id, ConsentType.PROCESSING, "v1")
    await service.grant(athlete_id, ConsentType.ART9_SPECIAL, "v1")

    with pytest.raises(ConsentError, match="minor_guardian"):
        await service.require_consent(athlete_id)

    await service.grant(athlete_id, ConsentType.MINOR_GUARDIAN, "v1")
    await service.require_consent(athlete_id)


@pytest.mark.asyncio
async def test_withdraw_preserves_audit_record_and_blocks_again(service_session) -> None:
    athlete_id = _seed_athlete(datetime.now(UTC).year - 25)
    service = ConsentService(service_session)
    await service.grant(athlete_id, ConsentType.PROCESSING, "v1")
    consent = await service.grant(athlete_id, ConsentType.ART9_SPECIAL, "v1")
    await service.require_consent(athlete_id)

    await service.withdraw(athlete_id, ConsentType.ART9_SPECIAL)

    with pytest.raises(ConsentError, match="art9_special"):
        await service.require_consent(athlete_id)
    stored = (
        await service_session.execute(
            select(Consent).where(Consent.consent_id == consent.consent_id)
        )
    ).scalar_one()
    assert stored.withdrawn_at is not None


@pytest.mark.asyncio
async def test_duplicate_grant_is_idempotent(service_session) -> None:
    athlete_id = _seed_athlete(datetime.now(UTC).year - 25)
    service = ConsentService(service_session)

    first = await service.grant(athlete_id, ConsentType.PROCESSING, "v1")
    second = await service.grant(athlete_id, ConsentType.PROCESSING, "v1")

    assert second.consent_id == first.consent_id
    count = (
        await service_session.execute(
            select(Consent).where(
                Consent.athlete_id == athlete_id,
                Consent.type == ConsentType.PROCESSING,
                Consent.version == "v1",
            )
        )
    ).scalars().all()
    assert len(count) == 1


@pytest.mark.asyncio
async def test_current_year_eighteen_boundary_matches_database_trigger(
    service_session,
) -> None:
    current_year = datetime.now(UTC).year
    boundary_minor_id = _seed_athlete(current_year - 18)
    adult_id = _seed_athlete(current_year - 19)
    with _connect("DATABASE_URL") as connection:
        questionnaire_id = _create_questionnaire(connection, "daily_wellness")

    service = ConsentService(service_session)
    for athlete_id in (boundary_minor_id, adult_id):
        await service.grant(athlete_id, ConsentType.PROCESSING, "v1")
        await service.grant(athlete_id, ConsentType.ART9_SPECIAL, "v1")

    assert await service.is_minor(boundary_minor_id) is True
    with pytest.raises(ConsentError, match="minor_guardian"):
        await service.require_consent(boundary_minor_id)
    with pytest.raises(DBAPIError, match="Consenso genitoriale"):
        async with service_session.begin_nested():
            await service_session.execute(
                text(
                    """
                    INSERT INTO core.questionnaire_response
                      (athlete_id, questionnaire_id, version, session_date)
                    VALUES (:athlete_id, :questionnaire_id, 'v1', :session_date)
                    """
                ),
                {
                    "athlete_id": boundary_minor_id,
                    "questionnaire_id": questionnaire_id,
                    "session_date": date.today(),
                },
            )

    await service.grant(
        boundary_minor_id,
        ConsentType.MINOR_GUARDIAN,
        "v1",
    )
    await service.require_consent(boundary_minor_id)
    await service_session.execute(
        text(
            """
            INSERT INTO core.questionnaire_response
              (athlete_id, questionnaire_id, version, session_date)
            VALUES (:athlete_id, :questionnaire_id, 'v1', :session_date)
            """
        ),
        {
            "athlete_id": boundary_minor_id,
            "questionnaire_id": questionnaire_id,
            "session_date": date.today(),
        },
    )

    assert await service.is_minor(adult_id) is False
    await service.require_consent(adult_id)
    await service_session.execute(
        text(
            """
            INSERT INTO core.questionnaire_response
              (athlete_id, questionnaire_id, version, session_date)
            VALUES (:athlete_id, :questionnaire_id, 'v1', :session_date)
            """
        ),
        {
            "athlete_id": adult_id,
            "questionnaire_id": questionnaire_id,
            "session_date": date.today(),
        },
    )
