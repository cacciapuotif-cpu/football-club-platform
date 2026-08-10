import pytest
from pydantic import ValidationError

from app.config import Settings


def test_settings_load_required_values_and_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://app_role:a@db/service")
    monkeypatch.setenv(
        "RESTRICTED_DATABASE_URL",
        "postgresql+asyncpg://identity_service_role:b@db/service",
    )
    monkeypatch.setenv("WHATSAPP_PROVIDER", "disabled")
    monkeypatch.setenv("WHATSAPP_API_KEY", "not-logged")
    monkeypatch.setenv("STAFF_API_KEY", "staff-secret")
    monkeypatch.setenv("STAFF_ACTOR_ID", "staff-stable-id")
    monkeypatch.setenv("PIPELINE_VERSION", "v1")

    settings = Settings()

    assert settings.token_ttl_hours == 48
    assert settings.whatsapp_api_key is not None
    assert settings.whatsapp_api_key.get_secret_value() == "not-logged"
    assert settings.redis_url == "redis://redis:6379/0"
    assert settings.scoring_recovery_days == 7
    assert settings.scoring_nightly_hour_utc == 2
    assert settings.retention_days == 365
    assert settings.derived_score_retention_days == 730
    assert settings.retention_nightly_hour_utc == 3


def test_settings_reject_same_database_for_both_trust_boundaries() -> None:
    values = {
        "database_url": "postgresql+asyncpg://same:secret@db/service",
        "restricted_database_url": "postgresql+asyncpg://same:secret@db/service",
        "whatsapp_provider": "disabled",
        "staff_api_key": "staff-secret",
        "staff_actor_id": "staff-stable-id",
        "pipeline_version": "v1",
    }

    with pytest.raises(ValidationError, match="must be different"):
        Settings(**values)


def test_settings_reject_non_positive_token_ttl() -> None:
    with pytest.raises(ValidationError):
        Settings(
            database_url="postgresql+asyncpg://app:a@db/service",
            restricted_database_url="postgresql+asyncpg://identity:b@db/service",
            token_ttl_hours=0,
            whatsapp_provider="disabled",
            staff_api_key="staff-secret",
            staff_actor_id="staff-stable-id",
            pipeline_version="v1",
        )
