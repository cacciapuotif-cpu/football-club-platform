from functools import lru_cache

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded exclusively from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    database_url: str
    restricted_database_url: str
    token_ttl_hours: int = Field(default=48, gt=0)
    whatsapp_provider: str
    whatsapp_api_key: SecretStr | None = None
    whatsapp_template_name: str = "nextgoal_questionnaire_link"
    whatsapp_template_language: str = "it"
    whatsapp_sender: str | None = None
    twilio_account_sid: str | None = None
    staff_api_key: SecretStr
    staff_actor_id: str = Field(min_length=1)
    bff_read_api_key: SecretStr | None = None
    provisioning_api_key: SecretStr | None = None
    pipeline_version: str = Field(min_length=1)
    redis_url: str = "redis://redis:6379/0"
    rq_queue_name: str = "questionnaires"
    scoring_recovery_days: int = Field(default=7, gt=0)
    scoring_nightly_hour_utc: int = Field(default=2, ge=0, le=23)
    retention_days: int = Field(default=365, gt=0)
    derived_score_retention_days: int = Field(default=730, gt=0)
    retention_nightly_hour_utc: int = Field(default=3, ge=0, le=23)

    @model_validator(mode="after")
    def databases_must_be_separate(self) -> "Settings":
        if self.database_url == self.restricted_database_url:
            raise ValueError("DATABASE_URL and RESTRICTED_DATABASE_URL must be different")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
