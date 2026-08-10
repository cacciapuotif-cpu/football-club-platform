import logging
import os
from datetime import UTC, date, datetime, timedelta
from uuid import UUID, uuid4

import httpx
import psycopg
import pytest
import pytest_asyncio

from app.config import Settings
from app.main import create_app
from db.engine import create_database_resources
from jobs.retention import run_retention
from tests.integration.test_initial_migration import (
    _alembic,
    _connect,
    _create_athlete,
    _create_questionnaire,
    _require_database_environment,
)

pytestmark = pytest.mark.integration

STAFF_HEADERS = {"Authorization": "Bearer integration-test-staff-key"}


@pytest.fixture(autouse=True)
def database_is_upgraded() -> None:
    _require_database_environment()
    _alembic("upgrade", "head")


def _settings() -> Settings:
    return Settings(
        database_url=os.environ["DATABASE_URL"],
        restricted_database_url=os.environ["RESTRICTED_DATABASE_URL"],
        whatsapp_provider="disabled",
        staff_api_key="integration-test-staff-key",
        staff_actor_id="integration-test-staff-id",
        pipeline_version="test",
        retention_days=30,
        derived_score_retention_days=365,
    )


@pytest_asyncio.fixture
async def gdpr_api():
    settings = _settings()
    resources = create_database_resources(settings)
    application = create_app(settings=settings, resources=resources)
    async with application.router.lifespan_context(application):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=application),
            base_url="http://testserver",
        ) as client:
            yield client
    await resources.close()


def _seed_identity(athlete_id: UUID) -> None:
    with _connect("MIGRATION_DATABASE_URL") as connection:
        connection.execute(
            """
            INSERT INTO restricted.athlete_identity
              (athlete_id, full_name, phone_e164, external_ref)
            VALUES (%s, 'Erase Me', '+393330000000', 'pii-reference')
            """,
            (athlete_id,),
        )


def _seed_response(
    athlete_id: UUID,
    *,
    session_date: date | None = None,
    submitted_at: datetime | None = None,
) -> tuple[UUID, UUID]:
    target_date = session_date or date.today()
    with _connect("DATABASE_URL") as connection:
        questionnaire_id = _create_questionnaire(connection, "daily_wellness")
        question_id = uuid4()
        connection.execute(
            """
            INSERT INTO core.question
              (id, questionnaire_id, code, text, scale, min, max, ord)
            VALUES (%s, %s, 'energy', 'Energia', 'likert5', 1, 5, 1)
            """,
            (question_id, questionnaire_id),
        )
        for consent_type in ("processing", "art9_special"):
            connection.execute(
                """
                INSERT INTO core.consent (athlete_id, type, version)
                VALUES (%s, %s, 'v1')
                ON CONFLICT (athlete_id, type, version) DO NOTHING
                """,
                (athlete_id, consent_type),
            )
        response_id = connection.execute(
            """
            INSERT INTO core.questionnaire_response
              (athlete_id, questionnaire_id, version, session_date, submitted_at)
            VALUES (%s, %s, 'v1', %s, COALESCE(%s, now()))
            RETURNING id
            """,
            (athlete_id, questionnaire_id, target_date, submitted_at),
        ).fetchone()[0]
        connection.execute(
            """
            INSERT INTO core.response_item (response_id, question_id, value_num)
            VALUES (%s, %s, 4)
            """,
            (response_id, question_id),
        )
    return response_id, questionnaire_id


def _count(role_url: str, statement: str, athlete_id: UUID) -> int:
    with _connect(role_url) as connection:
        return connection.execute(statement, (athlete_id,)).fetchone()[0]


@pytest.mark.asyncio
async def test_default_erasure_removes_identity_via_identity_role_and_keeps_core(
    gdpr_api,
) -> None:
    with _connect("DATABASE_URL") as connection:
        athlete_id = _create_athlete(connection, datetime.now(UTC).year - 25)
    response_id, _ = _seed_response(athlete_id)
    _seed_identity(athlete_id)

    response = await gdpr_api.delete(f"/athletes/{athlete_id}", headers=STAFF_HEADERS)

    assert response.status_code == 200
    assert response.json() == {
        "athlete_id": str(athlete_id),
        "identity_deleted": True,
        "core_deleted": False,
        "full": False,
    }
    assert _count(
        "MIGRATION_DATABASE_URL",
        "SELECT count(*) FROM restricted.athlete_identity WHERE athlete_id = %s",
        athlete_id,
    ) == 0
    assert _count(
        "DATABASE_URL",
        "SELECT count(*) FROM core.athlete WHERE athlete_id = %s",
        athlete_id,
    ) == 1
    assert _count(
        "DATABASE_URL",
        "SELECT count(*) FROM core.questionnaire_response WHERE id = %s",
        response_id,
    ) == 1
    with _connect("DATABASE_URL") as connection:
        audit = connection.execute(
            """
            SELECT actor_id, action, athlete_id, response_id, context
            FROM audit.data_access_log
            WHERE athlete_id = %s AND action = 'erasure_identity'
            ORDER BY id DESC LIMIT 1
            """,
            (athlete_id,),
        ).fetchone()
    assert audit == (
        "integration-test-staff-id",
        "erasure_identity",
        athlete_id,
        None,
        "DELETE /athletes/{athlete_id}",
    )


def test_app_role_cannot_delete_restricted_identity() -> None:
    with _connect("DATABASE_URL") as connection:
        athlete_id = _create_athlete(connection, datetime.now(UTC).year - 25)
    _seed_identity(athlete_id)

    with _connect("DATABASE_URL") as connection:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            connection.execute(
                "DELETE FROM restricted.athlete_identity WHERE athlete_id = %s",
                (athlete_id,),
            )


@pytest.mark.asyncio
async def test_full_erasure_cascades_core_but_preserves_pseudonymous_audit(
    gdpr_api,
) -> None:
    with _connect("DATABASE_URL") as connection:
        athlete_id = _create_athlete(connection, datetime.now(UTC).year - 25)
    _seed_response(athlete_id)
    _seed_identity(athlete_id)
    with _connect("DATABASE_URL") as connection:
        connection.execute(
            """
            INSERT INTO core.derived_score
              (athlete_id, date, code, value, pipeline_version)
            VALUES (%s, current_date, 'wellness_z', 0.5, 'test')
            """,
            (athlete_id,),
        )

    response = await gdpr_api.delete(
        f"/athletes/{athlete_id}?full=true",
        headers=STAFF_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["identity_deleted"] is True
    assert response.json()["core_deleted"] is True
    with _connect("DATABASE_URL") as connection:
        for table in (
            "athlete",
            "consent",
            "questionnaire_response",
            "response_item",
            "magic_link_token",
            "wearable_session",
            "derived_score",
            "whatsapp_dispatch_log",
        ):
            if table == "response_item":
                count = connection.execute(
                    """
                    SELECT count(*) FROM core.response_item AS item
                    JOIN core.questionnaire_response AS response
                      ON response.id = item.response_id
                    WHERE response.athlete_id = %s
                    """,
                    (athlete_id,),
                ).fetchone()[0]
            else:
                count = connection.execute(
                    f"SELECT count(*) FROM core.{table} WHERE athlete_id = %s",
                    (athlete_id,),
                ).fetchone()[0]
            assert count == 0, table
        audit = connection.execute(
            """
            SELECT actor_id, action FROM audit.data_access_log
            WHERE athlete_id = %s AND action = 'erasure_full'
            """,
            (athlete_id,),
        ).fetchone()
    assert audit == ("integration-test-staff-id", "erasure_full")


@pytest.mark.asyncio
async def test_response_read_is_pii_free_and_writes_append_only_audit(gdpr_api) -> None:
    with _connect("DATABASE_URL") as connection:
        athlete_id = _create_athlete(connection, datetime.now(UTC).year - 25)
    response_id, _ = _seed_response(athlete_id)

    response = await gdpr_api.get(
        f"/athletes/{athlete_id}/responses",
        headers=STAFF_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()[0]["response_id"] == str(response_id)
    assert response.json()[0]["answers"] == [
        {"code": "energy", "value_num": "4", "value_text": None}
    ]
    assert "full_name" not in response.text
    assert "phone" not in response.text
    with _connect("DATABASE_URL") as connection:
        audit_id, actor_id, context = connection.execute(
            """
            SELECT id, actor_id, context FROM audit.data_access_log
            WHERE athlete_id = %s AND response_id = %s AND action = 'read'
            ORDER BY id DESC LIMIT 1
            """,
            (athlete_id, response_id),
        ).fetchone()
        assert actor_id == "integration-test-staff-id"
        assert context == "/athletes/{athlete_id}/responses"
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            connection.execute(
                "UPDATE audit.data_access_log SET context = 'changed' WHERE id = %s",
                (audit_id,),
            )
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            connection.execute(
                "DELETE FROM audit.data_access_log WHERE id = %s",
                (audit_id,),
            )


def test_retention_deletes_only_expired_rows_and_logs_counts(
    monkeypatch,
    caplog,
) -> None:
    now = datetime.now(UTC)
    with _connect("DATABASE_URL") as connection:
        athlete_id = _create_athlete(connection, now.year - 25)
    old_response, _ = _seed_response(
        athlete_id,
        session_date=date.today() - timedelta(days=31),
        submitted_at=now - timedelta(days=31),
    )
    recent_response, _ = _seed_response(
        athlete_id,
        session_date=date.today() - timedelta(days=29),
        submitted_at=now - timedelta(days=29),
    )
    with _connect("DATABASE_URL") as connection:
        connection.execute(
            """
            INSERT INTO core.derived_score
              (athlete_id, date, code, value, pipeline_version)
            VALUES
              (%s, current_date - 366, 'wellness_z', 0.1, 'test'),
              (%s, current_date - 364, 'wellness_z', 0.2, 'test')
            """,
            (athlete_id, athlete_id),
        )

    monkeypatch.setattr("jobs.retention.get_settings", _settings)
    with caplog.at_level(logging.INFO, logger="jobs.retention"):
        result = run_retention(30, 365)

    with _connect("DATABASE_URL") as connection:
        response_states = connection.execute(
            """
            SELECT id FROM core.questionnaire_response
            WHERE id IN (%s, %s) ORDER BY id
            """,
            (old_response, recent_response),
        ).fetchall()
        old_items = connection.execute(
            "SELECT count(*) FROM core.response_item WHERE response_id = %s",
            (old_response,),
        ).fetchone()[0]
        score_dates = connection.execute(
            """
            SELECT date FROM core.derived_score
            WHERE athlete_id = %s ORDER BY date
            """,
            (athlete_id,),
        ).fetchall()
    assert response_states == [(recent_response,)]
    assert old_items == 0
    assert score_dates == [(date.today() - timedelta(days=364),)]
    assert result.responses_deleted >= 1
    assert result.derived_scores_deleted >= 1
    assert f"responses_deleted={result.responses_deleted}" in caplog.text
    assert f"derived_scores_deleted={result.derived_scores_deleted}" in caplog.text

    second = run_retention(30, 365)
    assert second.responses_deleted == 0
    assert second.derived_scores_deleted == 0
