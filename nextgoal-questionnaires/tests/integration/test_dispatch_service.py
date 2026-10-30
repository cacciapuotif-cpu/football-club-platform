import logging
import os
from dataclasses import dataclass
from datetime import UTC, date, datetime
from uuid import UUID

import pytest
import pytest_asyncio

from app.config import Settings
from db.engine import DatabaseResources, create_database_resources
from models.consent import ConsentType
from services.consent_service import ConsentError, ConsentService
from services.dispatch_service import DispatchResult, DispatchService
from services.identity_service import IdentityService
from services.token_service import TokenService
from services.whatsapp import MockProvider, ProviderResult
from tests.integration.test_initial_migration import (
    _alembic,
    _connect,
    _create_athlete,
    _create_questionnaire,
    _require_database_environment,
)

pytestmark = pytest.mark.integration

PHONE = "+393331234567"
FULL_NAME = "Identita Test Riservata"


@dataclass(frozen=True, slots=True)
class DispatchTarget:
    athlete_id: UUID
    questionnaire_id: UUID
    session_date: date


class TrackingIdentityService(IdentityService):
    def __init__(self, session) -> None:
        super().__init__(session)
        self.calls: list[UUID] = []

    async def resolve_phone(self, athlete_id: UUID) -> str | None:
        self.calls.append(athlete_id)
        return await super().resolve_phone(athlete_id)


@pytest.fixture(autouse=True)
def database_is_upgraded() -> None:
    _require_database_environment()
    _alembic("upgrade", "head")


def _settings() -> Settings:
    return Settings(
        database_url=os.environ["DATABASE_URL"],
        restricted_database_url=os.environ["RESTRICTED_DATABASE_URL"],
        token_ttl_hours=48,
        whatsapp_provider="mock",
        whatsapp_template_name="nextgoal_questionnaire_link",
        staff_api_key="integration-test-staff-key",
        staff_actor_id="integration-test-staff-id",
        pipeline_version="test",
    )


@pytest_asyncio.fixture
async def dispatch_database():
    settings = _settings()
    resources = create_database_resources(settings)
    yield resources, settings
    await resources.close()


def _seed_target() -> DispatchTarget:
    session_date = date.today()
    with _connect("DATABASE_URL") as connection:
        athlete_id = _create_athlete(connection, datetime.now(UTC).year - 25)
        questionnaire_id = _create_questionnaire(connection, "daily_wellness")
    with _connect("MIGRATION_DATABASE_URL") as connection:
        connection.execute(
            """
            INSERT INTO restricted.athlete_identity
              (athlete_id, full_name, phone_e164)
            VALUES (%s, %s, %s)
            """,
            (athlete_id, FULL_NAME, PHONE),
        )
    return DispatchTarget(athlete_id, questionnaire_id, session_date)


async def _grant_optin(resources: DatabaseResources, athlete_id: UUID) -> None:
    async with resources.sessions.core() as session:
        async with session.begin():
            await ConsentService(session).grant(
                athlete_id,
                ConsentType.WHATSAPP_OPTIN,
                "v1",
            )


async def _grant_dispatch_consents(
    resources: DatabaseResources,
    athlete_id: UUID,
) -> None:
    async with resources.sessions.core() as session:
        async with session.begin():
            service = ConsentService(session)
            for consent_type in (
                ConsentType.PROCESSING,
                ConsentType.ART9_SPECIAL,
                ConsentType.WHATSAPP_OPTIN,
            ):
                await service.grant(athlete_id, consent_type, "v1")


async def _withdraw_optin(resources: DatabaseResources, athlete_id: UUID) -> None:
    async with resources.sessions.core() as session:
        async with session.begin():
            await ConsentService(session).withdraw(
                athlete_id,
                ConsentType.WHATSAPP_OPTIN,
            )


async def _dispatch(
    resources: DatabaseResources,
    settings: Settings,
    provider: MockProvider,
    target: DispatchTarget,
) -> tuple[DispatchResult, TrackingIdentityService]:
    async with resources.sessions.core() as core_session:
        async with resources.sessions.identity() as identity_session:
            async with core_session.begin():
                async with identity_session.begin():
                    identity_service = TrackingIdentityService(identity_session)
                    service = DispatchService(
                        core_session=core_session,
                        identity_service=identity_service,
                        token_service=TokenService(core_session, settings),
                        provider=provider,
                        settings=settings,
                    )
                    result = await service.dispatch_questionnaire(
                        target.athlete_id,
                        target.questionnaire_id,
                        target.session_date,
                    )
    return result, identity_service


def _tokens(target: DispatchTarget) -> list[tuple]:
    with _connect("DATABASE_URL") as connection:
        return connection.execute(
            """
            SELECT token, used_at
            FROM core.magic_link_token
            WHERE athlete_id = %s AND questionnaire_id = %s
            ORDER BY issued_at, token
            """,
            (target.athlete_id, target.questionnaire_id),
        ).fetchall()


def _dispatch_rows(target: DispatchTarget) -> list[tuple]:
    with _connect("DATABASE_URL") as connection:
        return connection.execute(
            """
            SELECT token_suffix, provider, provider_msg_id, status::text, error_code
            FROM core.whatsapp_dispatch_log
            WHERE athlete_id = %s AND questionnaire_id = %s
            ORDER BY id
            """,
            (target.athlete_id, target.questionnaire_id),
        ).fetchall()


@pytest.mark.asyncio
async def test_opted_in_dispatch_sends_only_neutral_link_via_identity_service(
    dispatch_database,
) -> None:
    resources, settings = dispatch_database
    target = _seed_target()
    await _grant_dispatch_consents(resources, target.athlete_id)
    provider = MockProvider()

    result, identity_service = await _dispatch(resources, settings, provider, target)

    token = _tokens(target)[0][0]
    assert result.status == "sent"
    assert identity_service.calls == [target.athlete_id]
    assert len(provider.calls) == 1
    call = provider.calls[0]
    assert call.phone_e164 == PHONE
    assert call.template_name == "nextgoal_questionnaire_link"
    assert call.params == {"1": f"https://form.nextgoal/{token}"}
    assert list(call.params.values()) == [f"https://form.nextgoal/{token}"]
    assert FULL_NAME not in str(call.params)
    assert _dispatch_rows(target) == [
        (token[-6:], "mock", "mock-1", "sent", None)
    ]


@pytest.mark.asyncio
async def test_without_optin_records_opted_out_without_identity_send_or_token(
    dispatch_database,
) -> None:
    resources, settings = dispatch_database
    target = _seed_target()
    provider = MockProvider()

    result, identity_service = await _dispatch(resources, settings, provider, target)

    assert result.status == "opted_out"
    assert identity_service.calls == []
    assert provider.calls == []
    assert _tokens(target) == []
    assert _dispatch_rows(target) == [(None, "mock", None, "opted_out", None)]


@pytest.mark.asyncio
async def test_provider_failure_retry_reissues_and_invalidates_previous_token(
    dispatch_database,
) -> None:
    resources, settings = dispatch_database
    target = _seed_target()
    await _grant_dispatch_consents(resources, target.athlete_id)
    provider = MockProvider(
        [
            ProviderResult(status="failed", error_code="provider_503"),
            ProviderResult(status="sent", provider_msg_id="provider-retry-id"),
        ]
    )

    first, _ = await _dispatch(resources, settings, provider, target)
    first_token = _tokens(target)[0][0]
    second, _ = await _dispatch(resources, settings, provider, target)
    tokens = _tokens(target)

    assert first.status == "failed"
    assert first.error_code == "provider_503"
    assert second.status == "sent"
    assert len(tokens) == 2
    assert {token for token, _ in tokens} != {first_token}
    token_states = {token: used_at for token, used_at in tokens}
    assert token_states[first_token] is not None
    assert sum(used_at is None for used_at in token_states.values()) == 1
    assert [row[3] for row in _dispatch_rows(target)] == ["failed", "sent"]


@pytest.mark.asyncio
async def test_dispatch_logs_never_contain_token_phone_or_message_body(
    dispatch_database,
    caplog,
) -> None:
    resources, settings = dispatch_database
    target = _seed_target()
    await _grant_dispatch_consents(resources, target.athlete_id)
    provider = MockProvider()

    with caplog.at_level(logging.INFO, logger="services.dispatch_service"):
        await _dispatch(resources, settings, provider, target)

    token = _tokens(target)[0][0]
    link = f"https://form.nextgoal/{token}"
    messages = "\n".join(record.getMessage() for record in caplog.records)
    assert len(_dispatch_rows(target)[0][0]) == 6
    assert token[-6:] in messages
    for forbidden in (token, link, PHONE, FULL_NAME):
        assert forbidden not in messages
        assert forbidden not in str(_dispatch_rows(target))
    with _connect("MIGRATION_DATABASE_URL") as connection:
        forbidden_columns = connection.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'core'
              AND table_name = 'whatsapp_dispatch_log'
              AND column_name IN ('phone', 'phone_e164', 'body', 'message_body')
            """
        ).fetchall()
        assert forbidden_columns == []


@pytest.mark.asyncio
async def test_withdrawn_optin_blocks_later_dispatch(dispatch_database) -> None:
    resources, settings = dispatch_database
    target = _seed_target()
    await _grant_dispatch_consents(resources, target.athlete_id)
    provider = MockProvider()
    assert (await _dispatch(resources, settings, provider, target))[0].status == "sent"

    await _withdraw_optin(resources, target.athlete_id)
    blocked, identity_service = await _dispatch(resources, settings, provider, target)

    assert blocked.status == "opted_out"
    assert identity_service.calls == []
    assert len(provider.calls) == 1
    assert len(_tokens(target)) == 1
    assert [row[3] for row in _dispatch_rows(target)] == ["sent", "opted_out"]


@pytest.mark.asyncio
async def test_whatsapp_optin_does_not_satisfy_processing_consent(
    dispatch_database,
) -> None:
    resources, _ = dispatch_database
    target = _seed_target()
    await _grant_optin(resources, target.athlete_id)

    async with resources.sessions.core() as session:
        async with session.begin():
            with pytest.raises(ConsentError, match="processing or art9_special"):
                await ConsentService(session).require_consent(target.athlete_id)

    provider = MockProvider()
    blocked, identity_service = await _dispatch(resources, _settings(), provider, target)

    assert blocked.status == "failed"
    assert blocked.error_code == "processing_consent_required"
    assert identity_service.calls == []
    assert provider.calls == []
    assert _tokens(target) == []
