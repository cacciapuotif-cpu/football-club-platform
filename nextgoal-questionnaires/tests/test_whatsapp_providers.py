import pytest

from app.config import Settings
from services.whatsapp import (
    MockProvider,
    ThreeSixtyDialogProvider,
    TwilioProvider,
    create_whatsapp_provider,
)


def _settings(provider: str, **overrides) -> Settings:
    values = {
        "database_url": "postgresql+asyncpg://app_role:secret@postgres/core",
        "restricted_database_url": (
            "postgresql+asyncpg://identity_service_role:secret@postgres/restricted"
        ),
        "whatsapp_provider": provider,
        "whatsapp_api_key": "provider-secret",
        "whatsapp_sender": "+390000000000",
        "twilio_account_sid": "AC00000000000000000000000000000000",
        "staff_api_key": "staff-test-key",
        "staff_actor_id": "staff-test-id",
        "pipeline_version": "test",
    }
    values.update(overrides)
    return Settings(**values)


@pytest.mark.parametrize(
    ("provider_name", "provider_type"),
    [
        ("360dialog", ThreeSixtyDialogProvider),
        ("twilio", TwilioProvider),
        ("mock", MockProvider),
    ],
)
def test_provider_factory_selects_configured_adapter(provider_name, provider_type) -> None:
    assert isinstance(create_whatsapp_provider(_settings(provider_name)), provider_type)


def test_provider_factory_rejects_disabled_or_incomplete_configuration() -> None:
    with pytest.raises(ValueError, match="unsupported"):
        create_whatsapp_provider(_settings("disabled"))
    with pytest.raises(ValueError, match="TWILIO_ACCOUNT_SID"):
        create_whatsapp_provider(
            _settings("twilio", twilio_account_sid=None, whatsapp_sender=None)
        )
