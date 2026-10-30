import os
import subprocess
from datetime import UTC, date, datetime
from pathlib import Path
from uuid import UUID, uuid4

import psycopg
import pytest

pytestmark = pytest.mark.integration

SERVICE_ROOT = Path(__file__).resolve().parents[2]
REQUIRED_ENV = (
    "MIGRATION_DATABASE_URL",
    "DATABASE_URL",
    "RESTRICTED_DATABASE_URL",
)


def _require_database_environment() -> None:
    if os.getenv("RUN_DB_INTEGRATION") != "1":
        pytest.skip("set RUN_DB_INTEGRATION=1 to run PostgreSQL integration tests")
    missing = [name for name in REQUIRED_ENV if not os.getenv(name)]
    if missing:
        pytest.fail(f"missing integration environment: {', '.join(missing)}")


def _psycopg_url(name: str) -> str:
    value = os.environ[name]
    return value.replace("postgresql+asyncpg://", "postgresql://").replace(
        "postgresql+psycopg://", "postgresql://"
    )


def _alembic(command: str, target: str) -> None:
    subprocess.run(
        ["alembic", command, target],
        cwd=SERVICE_ROOT,
        env=os.environ.copy(),
        check=True,
        capture_output=True,
        text=True,
    )


@pytest.fixture(autouse=True)
def database_is_upgraded() -> None:
    _require_database_environment()
    _alembic("upgrade", "head")


def _connect(role_url: str) -> psycopg.Connection:
    return psycopg.connect(_psycopg_url(role_url), autocommit=True)


def _create_athlete(connection: psycopg.Connection, birth_year: int) -> UUID:
    athlete_id = uuid4()
    connection.execute(
        """
        INSERT INTO core.athlete (athlete_id, team_id, birth_year)
        VALUES (%s, %s, %s)
        """,
        (athlete_id, uuid4(), birth_year),
    )
    return athlete_id


def _create_questionnaire(
    connection: psycopg.Connection,
    questionnaire_type: str,
) -> UUID:
    questionnaire_id = uuid4()
    code = f"{questionnaire_type}-{questionnaire_id}"
    connection.execute(
        """
        INSERT INTO core.questionnaire (id, code, name, type, version)
        VALUES (%s, %s, %s, %s, 'v1')
        """,
        (questionnaire_id, code, code, questionnaire_type),
    )
    return questionnaire_id


def _grant_required_consents(
    connection: psycopg.Connection,
    athlete_id: UUID,
    *,
    guardian: bool = False,
) -> None:
    consent_types = ["processing", "art9_special"]
    if guardian:
        consent_types.append("minor_guardian")
    for consent_type in consent_types:
        connection.execute(
            """
            INSERT INTO core.consent (athlete_id, type, version)
            VALUES (%s, %s, 'v1')
            """,
            (athlete_id, consent_type),
        )


def _insert_response(
    connection: psycopg.Connection,
    athlete_id: UUID,
    questionnaire_id: UUID,
    session_date: date,
    session_id: UUID | None = None,
) -> None:
    connection.execute(
        """
        INSERT INTO core.questionnaire_response
          (athlete_id, questionnaire_id, version, session_date, session_id)
        VALUES (%s, %s, 'v1', %s, %s)
        """,
        (athlete_id, questionnaire_id, session_date, session_id),
    )


def test_real_questionnaire_seed_is_exact_and_contains_no_demo_responses() -> None:
    with _connect("MIGRATION_DATABASE_URL") as connection:
        questionnaires = connection.execute(
            """
            SELECT code, name, type::text, version, is_active
            FROM core.questionnaire
            WHERE code IN ('daily_wellness', 'srpe')
            ORDER BY code
            """
        ).fetchall()
        questions = connection.execute(
            """
            SELECT questionnaire.code, question.code, question.text,
                   question.scale::text, question.min, question.max,
                   question.reverse_scored, question.instrument_ref,
                   question.ord
            FROM core.questionnaire AS questionnaire
            JOIN core.question AS question
              ON question.questionnaire_id = questionnaire.id
            WHERE questionnaire.code IN ('daily_wellness', 'srpe')
            ORDER BY questionnaire.code, question.ord
            """
        ).fetchall()
        response_count = connection.execute(
            """
            SELECT count(*)
            FROM core.questionnaire_response AS response
            JOIN core.questionnaire AS questionnaire
              ON questionnaire.id = response.questionnaire_id
            WHERE questionnaire.code IN ('daily_wellness', 'srpe')
              AND questionnaire.version = 'v1'
            """
        ).fetchone()[0]

    assert questionnaires == [
        ("daily_wellness", "Wellness giornaliero", "daily_wellness", "v1", True),
        ("srpe", "sRPE post-sessione", "srpe", "v1", True),
    ]
    assert [(row[0], row[1], row[3], int(row[4]), int(row[5]), row[6]) for row in questions] == [
        ("daily_wellness", "sleep_quality", "likert5", 1, 5, False),
        ("daily_wellness", "fatigue", "likert5", 1, 5, True),
        ("daily_wellness", "muscle_soreness", "likert5", 1, 5, True),
        ("daily_wellness", "stress", "likert5", 1, 5, True),
        ("daily_wellness", "mood", "likert5", 1, 5, False),
        ("srpe", "rpe", "cr10", 0, 10, False),
    ]
    assert all(row[7] is None for row in questions)
    assert "Scegli 0 (per nulla)–10" in questions[-1][2]
    assert response_count == 0


def test_upgrade_and_downgrade_are_clean_and_idempotent() -> None:
    _alembic("downgrade", "base")
    _alembic("downgrade", "base")

    with _connect("MIGRATION_DATABASE_URL") as connection:
        core_schema, restricted_schema = connection.execute(
            "SELECT to_regnamespace('core'), to_regnamespace('restricted')"
        ).fetchone()
        assert core_schema is None
        assert restricted_schema is None

    _alembic("upgrade", "head")
    _alembic("upgrade", "head")

    with _connect("MIGRATION_DATABASE_URL") as connection:
        owners = connection.execute(
            """
            SELECT DISTINCT tableowner
            FROM pg_tables
            WHERE schemaname IN ('core', 'restricted')
            """
        ).fetchall()
        assert owners == [("migration_owner",)]


def test_audit_dispatch_revision_round_trip_is_clean() -> None:
    _alembic("downgrade", "0001_initial_schema")

    with _connect("MIGRATION_DATABASE_URL") as connection:
        audit_schema, dispatch_table, dispatch_type = connection.execute(
            """
            SELECT
              to_regnamespace('audit'),
              to_regclass('core.whatsapp_dispatch_log'),
              to_regtype('core.dispatch_status')
            """
        ).fetchone()
        assert audit_schema is None
        assert dispatch_table is None
        assert dispatch_type is None

    _alembic("upgrade", "head")
    _alembic("upgrade", "head")


def test_conservative_minor_boundary_revision_replaces_only_function() -> None:
    with _connect("MIGRATION_DATABASE_URL") as connection:
        trigger_oid = connection.execute(
            """
            SELECT oid
            FROM pg_trigger
            WHERE tgname = 'trg_enforce_consent'
              AND tgrelid = 'core.questionnaire_response'::regclass
            """
        ).fetchone()[0]
        function_source = connection.execute(
            """
            SELECT prosrc
            FROM pg_proc
            WHERE oid = 'core.enforce_consent()'::regprocedure
            """
        ).fetchone()[0]
        assert "birth_year >= extract" in function_source

    _alembic("downgrade", "0002_audit_dispatch_logs")
    with _connect("MIGRATION_DATABASE_URL") as connection:
        downgraded_trigger_oid = connection.execute(
            """
            SELECT oid
            FROM pg_trigger
            WHERE tgname = 'trg_enforce_consent'
              AND tgrelid = 'core.questionnaire_response'::regclass
            """
        ).fetchone()[0]
        function_source = connection.execute(
            """
            SELECT prosrc
            FROM pg_proc
            WHERE oid = 'core.enforce_consent()'::regprocedure
            """
        ).fetchone()[0]
        assert "birth_year > extract" in function_source
        assert "birth_year >= extract" not in function_source
        assert downgraded_trigger_oid == trigger_oid

    _alembic("upgrade", "head")
    with _connect("MIGRATION_DATABASE_URL") as connection:
        upgraded_trigger_oid, function_source = connection.execute(
            """
            SELECT t.oid, p.prosrc
            FROM pg_trigger AS t
            JOIN pg_proc AS p
              ON p.oid = 'core.enforce_consent()'::regprocedure
            WHERE t.tgname = 'trg_enforce_consent'
              AND t.tgrelid = 'core.questionnaire_response'::regclass
            """
        ).fetchone()
        assert upgraded_trigger_oid == trigger_oid
        assert "birth_year >= extract" in function_source


def test_whatsapp_optin_enum_revision_round_trip_is_clean() -> None:
    with _connect("MIGRATION_DATABASE_URL") as connection:
        labels = connection.execute(
            """
            SELECT enumlabel
            FROM pg_enum
            WHERE enumtypid = 'core.consent_type'::regtype
            ORDER BY enumsortorder
            """
        ).fetchall()
        assert labels.count(("whatsapp_optin",)) == 1

    _alembic("downgrade", "0003_conservative_minor_boundary")
    with _connect("MIGRATION_DATABASE_URL") as connection:
        # Downgrade is intentionally a no-op because PostgreSQL cannot remove
        # one enum value without rebuilding the type and all dependencies.
        labels = connection.execute(
            """
            SELECT enumlabel
            FROM pg_enum
            WHERE enumtypid = 'core.consent_type'::regtype
            """
        ).fetchall()
        assert ("whatsapp_optin",) in labels

    _alembic("upgrade", "head")
    _alembic("upgrade", "head")
    with _connect("MIGRATION_DATABASE_URL") as connection:
        count = connection.execute(
            """
            SELECT count(*)
            FROM pg_enum
            WHERE enumtypid = 'core.consent_type'::regtype
              AND enumlabel = 'whatsapp_optin'
            """
        ).fetchone()[0]
        assert count == 1


def test_app_role_cannot_read_restricted_identity() -> None:
    with _connect("DATABASE_URL") as connection:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            connection.execute("SELECT * FROM restricted.athlete_identity")


def test_only_identity_service_role_can_delete_restricted_identity() -> None:
    current_year = datetime.now(UTC).year
    with _connect("DATABASE_URL") as connection:
        athlete_id = _create_athlete(connection, current_year - 25)
    with _connect("MIGRATION_DATABASE_URL") as connection:
        connection.execute(
            """
            INSERT INTO restricted.athlete_identity
              (athlete_id, full_name, phone_e164)
            VALUES (%s, 'Role Boundary', '+393330000001')
            """,
            (athlete_id,),
        )
    with _connect("DATABASE_URL") as connection:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            connection.execute(
                "DELETE FROM restricted.athlete_identity WHERE athlete_id = %s",
                (athlete_id,),
            )
    with _connect("RESTRICTED_DATABASE_URL") as connection:
        deleted = connection.execute(
            """
            DELETE FROM restricted.athlete_identity
            WHERE athlete_id = %s
            RETURNING athlete_id
            """,
            (athlete_id,),
        ).fetchone()[0]
    assert deleted == athlete_id


def test_audit_and_dispatch_logs_are_append_only_for_app_role() -> None:
    current_year = datetime.now(UTC).year
    with _connect("DATABASE_URL") as connection:
        athlete_id = _create_athlete(connection, current_year - 25)
        questionnaire_id = _create_questionnaire(connection, "daily_wellness")

        audit_id = connection.execute(
            """
            INSERT INTO audit.data_access_log
              (actor_id, athlete_id, response_id, context)
            VALUES ('service:test', %s, NULL, '/integration-test')
            RETURNING id
            """,
            (athlete_id,),
        ).fetchone()[0]
        dispatch_id = connection.execute(
            """
            INSERT INTO core.whatsapp_dispatch_log
              (athlete_id, questionnaire_id, token_suffix, provider, status)
            VALUES (%s, %s, 'abc123', 'mock', 'sent')
            RETURNING id
            """,
            (athlete_id, questionnaire_id),
        ).fetchone()[0]

        assert connection.execute(
            "SELECT action FROM audit.data_access_log WHERE id = %s",
            (audit_id,),
        ).fetchone() == ("read",)
        assert connection.execute(
            "SELECT token_suffix FROM core.whatsapp_dispatch_log WHERE id = %s",
            (dispatch_id,),
        ).fetchone() == ("abc123",)

        forbidden_statements = (
            ("UPDATE audit.data_access_log SET context = 'changed' WHERE id = %s", audit_id),
            ("DELETE FROM audit.data_access_log WHERE id = %s", audit_id),
            (
                "UPDATE core.whatsapp_dispatch_log SET status = 'failed' WHERE id = %s",
                dispatch_id,
            ),
            ("DELETE FROM core.whatsapp_dispatch_log WHERE id = %s", dispatch_id),
        )
        for statement, row_id in forbidden_statements:
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                connection.execute(statement, (row_id,))


def test_trigger_rejects_missing_required_and_guardian_consents() -> None:
    current_year = datetime.now(UTC).year
    with _connect("DATABASE_URL") as connection:
        questionnaire_id = _create_questionnaire(connection, "daily_wellness")
        adult_id = _create_athlete(connection, current_year - 25)

        with pytest.raises(psycopg.errors.RaiseException, match="processing/art9"):
            _insert_response(connection, adult_id, questionnaire_id, date.today())

        minor_id = _create_athlete(connection, current_year - 12)
        _grant_required_consents(connection, minor_id)

        with pytest.raises(psycopg.errors.RaiseException, match="genitoriale"):
            _insert_response(connection, minor_id, questionnaire_id, date.today())


def test_partial_unique_indexes_enforce_daily_but_allow_distinct_sessions() -> None:
    current_year = datetime.now(UTC).year
    session_date = date.today()
    with _connect("DATABASE_URL") as connection:
        athlete_id = _create_athlete(connection, current_year - 25)
        _grant_required_consents(connection, athlete_id)

        wellness_id = _create_questionnaire(connection, "daily_wellness")
        _insert_response(connection, athlete_id, wellness_id, session_date)
        with pytest.raises(psycopg.errors.UniqueViolation):
            _insert_response(connection, athlete_id, wellness_id, session_date)

        srpe_id = _create_questionnaire(connection, "srpe")
        session_ids = [uuid4(), uuid4()]
        for session_id in session_ids:
            connection.execute(
                """
                INSERT INTO core.wearable_session
                  (session_id, athlete_id, session_date, source_device)
                VALUES (%s, %s, %s, 'integration-test')
                """,
                (session_id, athlete_id, session_date),
            )
            _insert_response(
                connection,
                athlete_id,
                srpe_id,
                session_date,
                session_id,
            )

        count = connection.execute(
            """
            SELECT count(*) FROM core.questionnaire_response
            WHERE athlete_id = %s AND questionnaire_id = %s
            """,
            (athlete_id, srpe_id),
        ).fetchone()[0]
        assert count == 2


def test_core_contains_no_identity_columns_and_temporal_types_match() -> None:
    with _connect("MIGRATION_DATABASE_URL") as connection:
        pii_columns = connection.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'core'
              AND column_name IN
                ('full_name', 'phone_e164', 'guardian_name', 'guardian_phone',
                 'external_ref')
            """
        ).fetchall()
        assert pii_columns == []

        invalid_temporal_types = connection.execute(
            """
            SELECT table_name, column_name, data_type
            FROM information_schema.columns
            WHERE table_schema IN ('core', 'restricted')
              AND (
                (column_name LIKE '%_at' AND data_type <> 'timestamp with time zone')
                OR (column_name IN ('session_date', 'date') AND data_type <> 'date')
              )
            """
        ).fetchall()
        assert invalid_temporal_types == []
