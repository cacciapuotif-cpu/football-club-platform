import os
from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest
import pytest_asyncio

from app.config import Settings
from db.engine import create_database_resources
from jobs.scoring import compute_derived_scores
from services.dispatch_service import DispatchService
from services.honest_insight_service import (
    dispatch_summary,
    forecast_for_athlete,
    insight_feed,
    readiness_for_athlete,
)
from services.identity_service import IdentityService
from services.provisioning_service import upsert_provisioned_athlete
from services.token_service import TokenService
from services.whatsapp import MockProvider
from tests.integration.test_initial_migration import (
    _alembic,
    _connect,
    _create_athlete,
    _create_questionnaire,
    _grant_required_consents,
    _insert_response,
    _require_database_environment,
)
from tests.integration.test_scoring_job import (
    _insert_srpe,
    _insert_wellness,
    _seed_load_series,
    _seed_target,
    _seed_wellness_baseline,
)

pytestmark = pytest.mark.integration


@pytest.fixture(autouse=True)
def database_is_upgraded() -> None:
    _require_database_environment()
    _alembic("upgrade", "head")


@pytest_asyncio.fixture
async def resources():
    settings = Settings(
        database_url=os.environ["DATABASE_URL"],
        restricted_database_url=os.environ["RESTRICTED_DATABASE_URL"],
        staff_api_key="integration-test-staff-key",
        staff_actor_id="integration-test-staff-id",
        bff_read_api_key="integration-test-bff-read-key",
        provisioning_api_key="integration-test-provisioning-key",
        pipeline_version="test",
    )
    database = create_database_resources(settings)
    yield database
    await database.close()


def test_dispatch_target_revision_round_trip_and_role_grants() -> None:
    with _connect("DATABASE_URL") as connection:
        columns = connection.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'core'
              AND table_name = 'whatsapp_dispatch_log'
              AND column_name IN ('session_date', 'session_id')
            ORDER BY column_name
            """
        ).fetchall()
        assert columns == [("session_date",), ("session_id",)]

    _alembic("downgrade", "0005_identity_erasure_privilege")
    with _connect("MIGRATION_DATABASE_URL") as connection:
        columns = connection.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'core'
              AND table_name = 'whatsapp_dispatch_log'
              AND column_name IN ('session_date', 'session_id')
            """
        ).fetchall()
        assert columns == []
    _alembic("upgrade", "head")


@pytest.mark.asyncio
async def test_retry_targets_count_once_in_response_rate(resources) -> None:
    target_date = date.today()
    with _connect("DATABASE_URL") as connection:
        athlete_id = _create_athlete(connection, datetime.now(UTC).year - 25)
        team_id = connection.execute(
            "SELECT team_id FROM core.athlete WHERE athlete_id = %s",
            (athlete_id,),
        ).fetchone()[0]
        _grant_required_consents(connection, athlete_id)
        questionnaire_id = _create_questionnaire(connection, "daily_wellness")
        second_questionnaire_id = _create_questionnaire(
            connection,
            "weekly_psych",
        )
        session_ids = [uuid4(), uuid4()]
        for session_id in session_ids:
            connection.execute(
                """
                INSERT INTO core.wearable_session
                  (session_id, athlete_id, session_date, source_device)
                VALUES (%s, %s, %s, 'dispatch-dedup-test')
                """,
                (session_id, athlete_id, target_date),
            )
        connection.execute(
            """
            INSERT INTO core.whatsapp_dispatch_log
              (athlete_id, questionnaire_id, provider, status, session_date, session_id)
            VALUES
              (%s, %s, 'mock', 'failed', %s, %s),
              (%s, %s, 'mock', 'sent', %s, %s),
              (%s, %s, 'mock', 'sent', %s, %s),
              (%s, %s, 'mock', 'opted_out', %s, NULL)
            """,
            (
                athlete_id,
                questionnaire_id,
                target_date,
                session_ids[0],
                athlete_id,
                questionnaire_id,
                target_date,
                session_ids[0],
                athlete_id,
                questionnaire_id,
                target_date,
                session_ids[1],
                athlete_id,
                second_questionnaire_id,
                target_date,
            ),
        )
        _insert_response(
            connection,
            athlete_id,
            questionnaire_id,
            target_date,
        )

    async with resources.sessions.core() as session:
        result = await dispatch_summary(session, team_id, "7d", 7)

    assert result.sent == 1
    assert result.failed == 1
    assert result.opted_out == 1
    assert result.responded == 1
    assert result.response_rate == 0.5
    assert result.delivered is None


@pytest.mark.asyncio
async def test_readiness_forecast_and_insight_gate_share_backend_state(resources) -> None:
    target_date = date.today()
    target = _seed_target()
    history = [1, 2, 3, 4, 5, 2, 3, 4, 2, 3, 4, 1, 5, 2]
    _seed_wellness_baseline(target, target_date, history, 1)
    _seed_load_series(target, target_date, [1] * 24 + [10, 20, 40, 80])
    compute_derived_scores(target.athlete_id, target_date, "validated-inputs-v1")
    with _connect("DATABASE_URL") as connection:
        team_id = connection.execute(
            "SELECT team_id FROM core.athlete WHERE athlete_id = %s",
            (target.athlete_id,),
        ).fetchone()[0]

    async with resources.sessions.core() as session:
        readiness = await readiness_for_athlete(
            session,
            target.athlete_id,
            target_date,
        )
        forecast = await forecast_for_athlete(
            session,
            target.athlete_id,
            "readiness",
            target_date,
        )
        feed = await insight_feed(session, team_id, target_date)

    assert readiness is not None
    assert readiness.baseline_ready is True
    assert readiness.state in {"amber", "red"}
    assert any(factor.code == "wellness_z" for factor in readiness.factors)
    metric_by_code = {metric.code: metric for metric in readiness.metrics}
    assert {"wellness_index", "srpe_load", "sprint_distance", "energy", "fatigue"} <= (
        metric_by_code.keys()
    )
    assert metric_by_code["energy"].baseline_ready is True
    assert metric_by_code["fatigue"].baseline_ready is True
    assert forecast is not None
    assert forecast.status == "unvalidated"
    assert forecast.points == []
    assert feed.cold_start is False
    assert feed.cards == []


def _seed_sustained_insight_inputs(
    target,
    target_date: date,
    *,
    include_external: bool,
    both_wellness_components_low: bool,
) -> None:
    load_start = target_date - timedelta(days=41)
    for offset in range(42):
        observed = load_start + timedelta(days=offset)
        internal_value = 3 if offset >= 37 else (2 if offset % 2 == 0 else 4)
        session_id = _insert_srpe(
            target,
            observed,
            rpe=internal_value,
            duration=1,
        )
        if include_external:
            external_value = 30 if offset >= 37 else (2 if offset % 2 == 0 else 4)
            with _connect("DATABASE_URL") as connection:
                connection.execute(
                    """
                    UPDATE core.wearable_session
                    SET total_distance = %s
                    WHERE session_id = %s
                    """,
                    (external_value, session_id),
                )

    wellness_start = target_date - timedelta(days=27)
    for offset in range(28):
        observed = wellness_start + timedelta(days=offset)
        if offset >= 23:
            energy = 1
            fatigue_raw = 5 if both_wellness_components_low else 3
        else:
            transformed = 2 if offset % 2 == 0 else 4
            energy = transformed
            fatigue_raw = 6 - transformed
        _insert_wellness(
            target,
            observed,
            energy=energy,
            fatigue_raw=fatigue_raw,
        )


@pytest.mark.asyncio
async def test_sustained_effect_emits_one_non_causal_card_with_two_series(
    resources,
) -> None:
    target_date = date.today()
    target = _seed_target()
    _seed_sustained_insight_inputs(
        target,
        target_date,
        include_external=False,
        both_wellness_components_low=False,
    )
    with _connect("DATABASE_URL") as connection:
        team_id = connection.execute(
            "SELECT team_id FROM core.athlete WHERE athlete_id = %s",
            (target.athlete_id,),
        ).fetchone()[0]

    async with resources.sessions.core() as session:
        feed = await insight_feed(session, team_id, target_date)

    assert feed.cold_start is False
    assert len(feed.cards) == 1
    card = feed.cards[0]
    assert card.athlete_id == target.athlete_id
    assert "vale un check" in card.headline
    assert "causa" not in card.headline.casefold()
    assert "perché" not in card.headline.casefold()
    assert len(card.overlay["series"]) == 2
    assert all(series["points"] for series in card.overlay["series"])


@pytest.mark.asyncio
async def test_multiple_connections_are_ranked_and_capped_per_athlete(
    resources,
) -> None:
    target_date = date.today()
    target = _seed_target()
    _seed_sustained_insight_inputs(
        target,
        target_date,
        include_external=True,
        both_wellness_components_low=True,
    )
    with _connect("DATABASE_URL") as connection:
        team_id = connection.execute(
            "SELECT team_id FROM core.athlete WHERE athlete_id = %s",
            (target.athlete_id,),
        ).fetchone()[0]

    async with resources.sessions.core() as session:
        feed = await insight_feed(session, team_id, target_date)

    assert len(feed.cards) == 2
    assert all(card.athlete_id == target.athlete_id for card in feed.cards)
    assert feed.cards[0].headline.startswith("Carico esterno")
    assert "mentre il carico percepito" in feed.cards[0].headline


@pytest.mark.asyncio
async def test_sustained_values_never_emit_without_ready_baseline(resources) -> None:
    target_date = date.today()
    target = _seed_target()
    _seed_load_series(target, target_date, [3] * 28)
    for offset in range(13):
        _insert_wellness(
            target,
            target_date - timedelta(days=12 - offset),
            energy=1,
            fatigue_raw=5,
        )
    with _connect("DATABASE_URL") as connection:
        team_id = connection.execute(
            "SELECT team_id FROM core.athlete WHERE athlete_id = %s",
            (target.athlete_id,),
        ).fetchone()[0]

    async with resources.sessions.core() as session:
        feed = await insight_feed(session, team_id, target_date)

    assert feed.cold_start is True
    assert feed.days_remaining == 2
    assert feed.cards == []


@pytest.mark.asyncio
async def test_missing_data_returns_honest_empty_states(resources) -> None:
    with _connect("DATABASE_URL") as connection:
        athlete_id = _create_athlete(connection, datetime.now(UTC).year - 25)
        team_id = connection.execute(
            "SELECT team_id FROM core.athlete WHERE athlete_id = %s",
            (athlete_id,),
        ).fetchone()[0]

    async with resources.sessions.core() as session:
        readiness = await readiness_for_athlete(session, athlete_id, date.today())
        forecast = await forecast_for_athlete(
            session,
            athlete_id,
            "readiness",
            date.today(),
        )
        feed = await insight_feed(session, team_id, date.today())

    assert readiness is not None
    assert readiness.state == "insufficient_data"
    assert readiness.factors == []
    assert forecast is not None
    assert forecast.status == "baseline"
    assert forecast.days_remaining == 28
    assert forecast.points == []
    assert feed.cold_start is True
    assert feed.cards == []
    assert feed.days_remaining == 28


@pytest.mark.asyncio
async def test_platform_uuid_provisioning_is_idempotent_and_never_grants_consent(
    resources,
) -> None:
    athlete_id = _seed_target().athlete_id
    team_id = uuid4()
    questionnaire_id = None
    with _connect("DATABASE_URL") as connection:
        connection.execute("DELETE FROM core.athlete WHERE athlete_id = %s", (athlete_id,))
        questionnaire_id = _create_questionnaire(connection, "daily_wellness")

    async with resources.sessions.core() as session:
        async with session.begin():
            await upsert_provisioned_athlete(
                session,
                athlete_id=athlete_id,
                team_id=team_id,
                birth_year=2004,
                active=True,
            )
            await upsert_provisioned_athlete(
                session,
                athlete_id=athlete_id,
                team_id=team_id,
                birth_year=2004,
                active=False,
            )

    with _connect("DATABASE_URL") as connection:
        row = connection.execute(
            "SELECT team_id, birth_year, active FROM core.athlete WHERE athlete_id = %s",
            (athlete_id,),
        ).fetchone()
        consent_count = connection.execute(
            "SELECT count(*) FROM core.consent WHERE athlete_id = %s",
            (athlete_id,),
        ).fetchone()[0]
    assert row == (team_id, 2004, False)
    assert consent_count == 0

    settings = Settings(
        database_url=os.environ["DATABASE_URL"],
        restricted_database_url=os.environ["RESTRICTED_DATABASE_URL"],
        whatsapp_provider="mock",
        staff_api_key="integration-test-staff-key",
        staff_actor_id="integration-test-staff-id",
        pipeline_version="test",
    )
    provider = MockProvider()
    async with resources.sessions.core() as core_session:
        async with resources.sessions.identity() as identity_session:
            async with core_session.begin():
                result = await DispatchService(
                    core_session,
                    IdentityService(identity_session),
                    TokenService(core_session, settings),
                    provider,
                    settings,
                ).dispatch_questionnaire(
                    athlete_id,
                    questionnaire_id,
                    date.today(),
                )
    assert result.status == "opted_out"
    assert provider.calls == []

    with _connect("DATABASE_URL") as connection:
        with pytest.raises(Exception, match="Consenso mancante"):
            connection.execute(
                """
                INSERT INTO core.questionnaire_response
                  (athlete_id, questionnaire_id, version, session_date, channel)
                VALUES (%s, %s, 'v1', %s, 'web')
                """,
                (athlete_id, questionnaire_id, date.today()),
            )


@pytest.mark.asyncio
async def test_latest_backtest_controls_forecast_visibility(resources) -> None:
    target_date = date.today()
    target = _seed_target()
    _seed_wellness_baseline(
        target,
        target_date,
        [1, 2, 3, 4, 5, 2, 3, 4, 2, 3, 4, 1, 5, 2],
        3,
    )
    _seed_load_series(target, target_date, [10] * 28)
    compute_derived_scores(target.athlete_id, target_date, "validated-inputs-v1")
    model = "honest-readiness-v1"
    horizon = target_date + timedelta(days=7)
    with _connect("DATABASE_URL") as connection:
        connection.execute(
            """
            INSERT INTO core.forecast_point
              (athlete_id, target, model, generated_at, horizon_date,
               point, lower, upper)
            VALUES (%s, 'readiness', %s, %s, %s, 0.7, 0.5, 0.9)
            """,
            (target.athlete_id, model, datetime.now(UTC), horizon),
        )
        connection.execute(
            """
            INSERT INTO core.forecast_backtest
              (target, model, passed, computed_at)
            VALUES ('readiness', %s, true, %s)
            """,
            (model, datetime.now(UTC) - timedelta(minutes=1)),
        )

    async with resources.sessions.core() as session:
        validated = await forecast_for_athlete(
            session,
            target.athlete_id,
            "readiness",
            target_date,
        )
    assert validated is not None
    assert validated.status == "validated"
    assert validated.model == model
    assert validated.points == [
        {
            "horizon_date": horizon,
            "point": 0.7,
            "lower": 0.5,
            "upper": 0.9,
        }
    ]

    with _connect("DATABASE_URL") as connection:
        connection.execute(
            """
            INSERT INTO core.forecast_backtest
              (target, model, passed, computed_at)
            VALUES ('readiness', %s, false, %s)
            """,
            (model, datetime.now(UTC)),
        )
    async with resources.sessions.core() as session:
        decayed = await forecast_for_athlete(
            session,
            target.athlete_id,
            "readiness",
            target_date,
        )
    assert decayed is not None
    assert decayed.status == "unvalidated"
    assert decayed.model == model
    assert decayed.points == []
