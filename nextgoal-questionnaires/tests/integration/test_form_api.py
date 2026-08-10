import asyncio
import os
from dataclasses import dataclass
from datetime import UTC, date, datetime
from uuid import UUID, uuid4

import httpx
import pytest
import pytest_asyncio

from app.config import Settings
from app.main import create_app
from db.engine import DatabaseResources, create_database_resources
from models.consent import ConsentType
from services.consent_service import ConsentService
from services.token_service import TokenService
from tests.integration.test_initial_migration import (
    _alembic,
    _connect,
    _create_athlete,
    _create_questionnaire,
    _require_database_environment,
)

pytestmark = pytest.mark.integration


@dataclass(frozen=True, slots=True)
class FormTarget:
    athlete_id: UUID
    questionnaire_id: UUID
    session_date: date
    session_id: UUID | None
    fatigue_question_id: UUID
    energy_question_id: UUID


@pytest.fixture(autouse=True)
def database_is_upgraded() -> None:
    _require_database_environment()
    _alembic("upgrade", "head")


def _settings() -> Settings:
    return Settings(
        database_url=os.environ["DATABASE_URL"],
        restricted_database_url=os.environ["RESTRICTED_DATABASE_URL"],
        token_ttl_hours=48,
        whatsapp_provider="disabled",
        staff_api_key="integration-test-staff-key",
        staff_actor_id="integration-test-staff-id",
        pipeline_version="test",
    )


@pytest_asyncio.fixture
async def form_api():
    settings = _settings()
    resources = create_database_resources(settings)
    application = create_app(settings=settings, resources=resources)
    async with application.router.lifespan_context(application):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=application),
            base_url="http://testserver",
        ) as client:
            yield client, resources, settings
    await resources.close()


def _seed_form_target(*, with_session: bool = False) -> FormTarget:
    session_date = date.today()
    with _connect("DATABASE_URL") as connection:
        athlete_id = _create_athlete(connection, datetime.now(UTC).year - 25)
        questionnaire_id = _create_questionnaire(connection, "daily_wellness")
        fatigue_question_id = uuid4()
        energy_question_id = uuid4()
        connection.execute(
            """
            INSERT INTO core.question
              (id, questionnaire_id, code, text, scale, min, max,
               reverse_scored, ord)
            VALUES
              (%s, %s, 'fatigue', 'Fatica percepita', 'likert5', 1, 5, true, 1),
              (%s, %s, 'energy', 'Livello di energia', 'likert5', 1, 5, false, 2)
            """,
            (
                fatigue_question_id,
                questionnaire_id,
                energy_question_id,
                questionnaire_id,
            ),
        )
        session_id = None
        if with_session:
            session_id = uuid4()
            connection.execute(
                """
                INSERT INTO core.wearable_session
                  (session_id, athlete_id, session_date, source_device)
                VALUES (%s, %s, %s, 'integration-test')
                """,
                (session_id, athlete_id, session_date),
            )
    return FormTarget(
        athlete_id=athlete_id,
        questionnaire_id=questionnaire_id,
        session_date=session_date,
        session_id=session_id,
        fatigue_question_id=fatigue_question_id,
        energy_question_id=energy_question_id,
    )


async def _grant_required_consents(
    resources: DatabaseResources,
    target: FormTarget,
) -> None:
    async with resources.sessions.core() as session:
        async with session.begin():
            service = ConsentService(session)
            await service.grant(target.athlete_id, ConsentType.PROCESSING, "v1")
            await service.grant(target.athlete_id, ConsentType.ART9_SPECIAL, "v1")


async def _issue(
    resources: DatabaseResources,
    settings: Settings,
    target: FormTarget,
) -> str:
    async with resources.sessions.core() as session:
        async with session.begin():
            return await TokenService(session, settings).issue(
                target.athlete_id,
                target.questionnaire_id,
                target.session_date,
                target.session_id,
            )


def _valid_body(*, fatigue: int = 2, energy: int = 4) -> dict:
    return {
        "answers": [
            {"code": "energy", "value": energy},
            {"code": "fatigue", "value": fatigue},
        ]
    }


def _token_state(token: str) -> tuple:
    with _connect("DATABASE_URL") as connection:
        return connection.execute(
            """
            SELECT used_at, expires_at
            FROM core.magic_link_token
            WHERE token = %s
            """,
            (token,),
        ).fetchone()


def _response_count(athlete_id: UUID) -> int:
    with _connect("DATABASE_URL") as connection:
        return connection.execute(
            """
            SELECT count(*)
            FROM core.questionnaire_response
            WHERE athlete_id = %s
            """,
            (athlete_id,),
        ).fetchone()[0]


@pytest.mark.asyncio
async def test_get_valid_form_is_ordered_pii_free_and_invalid_is_generic(form_api) -> None:
    client, resources, settings = form_api
    target = _seed_form_target()
    token = await _issue(resources, settings, target)

    valid = await client.get(f"/form/{token}")

    assert valid.status_code == 200
    assert [question["code"] for question in valid.json()["questions"]] == [
        "fatigue",
        "energy",
    ]
    serialized = valid.text.lower()
    for forbidden in (
        "athlete_id",
        "session_id",
        "birth_year",
        "full_name",
        "phone",
        token,
    ):
        assert forbidden not in serialized
    assert _token_state(token)[0] is None

    with _connect("DATABASE_URL") as connection:
        connection.execute(
            """
            UPDATE core.magic_link_token
            SET expires_at = now() - interval '1 second'
            WHERE token = %s
            """,
            (token,),
        )
    expired = await client.get(f"/form/{token}")
    unknown = await client.get(f"/form/{'0' * 64}")

    assert expired.status_code == unknown.status_code == 400
    assert expired.json() == unknown.json() == {"detail": "link non valido o scaduto"}


@pytest.mark.asyncio
async def test_valid_post_uses_token_context_and_stores_raw_items(form_api) -> None:
    client, resources, settings = form_api
    target = _seed_form_target(with_session=True)
    await _grant_required_consents(resources, target)
    token = await _issue(resources, settings, target)

    response = await client.post(f"/form/{token}", json=_valid_body())

    assert response.status_code == 201
    assert response.json() == {"status": "submitted"}
    with _connect("DATABASE_URL") as connection:
        stored_response = connection.execute(
            """
            SELECT id, athlete_id, questionnaire_id, version, session_date,
                   session_id, channel::text
            FROM core.questionnaire_response
            WHERE athlete_id = %s
            """,
            (target.athlete_id,),
        ).fetchone()
        assert stored_response[1:] == (
            target.athlete_id,
            target.questionnaire_id,
            "v1",
            target.session_date,
            target.session_id,
            "whatsapp",
        )
        items = connection.execute(
            """
            SELECT q.code, ri.value_num, ri.value_text
            FROM core.response_item AS ri
            JOIN core.question AS q ON q.id = ri.question_id
            WHERE ri.response_id = %s
            ORDER BY q.code
            """,
            (stored_response[0],),
        ).fetchall()
        assert items == [("energy", 4, None), ("fatigue", 2, None)]
    assert _token_state(token)[0] is not None


@pytest.mark.asyncio
async def test_invalid_answers_roll_back_response_and_token_consumption(form_api) -> None:
    client, resources, settings = form_api
    target = _seed_form_target()
    await _grant_required_consents(resources, target)
    token = await _issue(resources, settings, target)
    invalid_bodies = [
        _valid_body(fatigue=6),
        {"answers": [{"code": "fatigue", "value": 2}]},
        {
            "answers": [
                {"code": "fatigue", "value": 2},
                {"code": "energy", "value": 4},
                {"code": "unknown", "value": 1},
            ]
        },
        {
            "answers": [
                {"code": "fatigue", "value": "invalid"},
                {"code": "energy", "value": 4},
            ]
        },
    ]

    for body in invalid_bodies:
        response = await client.post(f"/form/{token}", json=body)
        assert response.status_code == 422
        assert response.json() == {"detail": "risposte non valide"}

    assert _response_count(target.athlete_id) == 0
    assert _token_state(token)[0] is None


@pytest.mark.asyncio
async def test_second_post_is_conflict_without_duplicate_response(form_api) -> None:
    client, resources, settings = form_api
    target = _seed_form_target()
    await _grant_required_consents(resources, target)
    token = await _issue(resources, settings, target)

    first = await client.post(f"/form/{token}", json=_valid_body())
    second = await client.post(f"/form/{token}", json=_valid_body())

    assert first.status_code == 201
    assert second.status_code == 409
    assert second.json() == {"detail": "link non valido o scaduto"}
    assert _response_count(target.athlete_id) == 1


@pytest.mark.asyncio
async def test_unique_response_conflict_rolls_back_new_token_consumption(form_api) -> None:
    client, resources, settings = form_api
    target = _seed_form_target()
    await _grant_required_consents(resources, target)
    first_token = await _issue(resources, settings, target)
    assert (await client.post(f"/form/{first_token}", json=_valid_body())).status_code == 201

    retry_token = await _issue(resources, settings, target)
    conflict = await client.post(f"/form/{retry_token}", json=_valid_body())

    assert conflict.status_code == 409
    assert conflict.json() == {"detail": "risposta già inviata"}
    assert _response_count(target.athlete_id) == 1
    assert _token_state(retry_token)[0] is None


@pytest.mark.asyncio
async def test_post_without_consent_rolls_back(form_api) -> None:
    client, resources, settings = form_api
    target = _seed_form_target()
    token = await _issue(resources, settings, target)

    response = await client.post(f"/form/{token}", json=_valid_body())

    assert response.status_code == 403
    assert response.json() == {"detail": "consenso richiesto"}
    assert _response_count(target.athlete_id) == 0
    assert _token_state(token)[0] is None


@pytest.mark.asyncio
async def test_withdrawn_art9_consent_blocks_next_submit_without_cache(form_api) -> None:
    client, resources, settings = form_api
    target = _seed_form_target()
    await _grant_required_consents(resources, target)
    async with resources.sessions.core() as session:
        async with session.begin():
            await ConsentService(session).withdraw(
                target.athlete_id,
                ConsentType.ART9_SPECIAL,
            )
    token = await _issue(resources, settings, target)

    response = await client.post(f"/form/{token}", json=_valid_body())

    assert response.status_code == 403
    assert _response_count(target.athlete_id) == 0
    assert _token_state(token)[0] is None


@pytest.mark.asyncio
async def test_reverse_scored_question_is_stored_unmodified(form_api) -> None:
    client, resources, settings = form_api
    target = _seed_form_target()
    await _grant_required_consents(resources, target)
    token = await _issue(resources, settings, target)

    response = await client.post(
        f"/form/{token}",
        json=_valid_body(fatigue=1),
    )

    assert response.status_code == 201
    with _connect("DATABASE_URL") as connection:
        stored = connection.execute(
            """
            SELECT ri.value_num
            FROM core.response_item AS ri
            WHERE ri.question_id = %s
            """,
            (target.fatigue_question_id,),
        ).fetchone()[0]
    assert stored == 1


@pytest.mark.asyncio
async def test_two_concurrent_posts_have_one_created_and_one_conflict(form_api) -> None:
    client, resources, settings = form_api
    target = _seed_form_target()
    await _grant_required_consents(resources, target)
    token = await _issue(resources, settings, target)

    first, second = await asyncio.gather(
        client.post(f"/form/{token}", json=_valid_body()),
        client.post(f"/form/{token}", json=_valid_body()),
    )

    assert sorted([first.status_code, second.status_code]) == [201, 409]
    assert _response_count(target.athlete_id) == 1
