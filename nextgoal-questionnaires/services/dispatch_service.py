import logging
from dataclasses import dataclass
from datetime import date
from typing import Literal
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from models.consent import ConsentType
from services.consent_service import ConsentError, ConsentService
from services.identity_service import IdentityService
from services.token_service import TokenService, token_suffix
from services.whatsapp.base import ProviderResult, WhatsAppProvider

logger = logging.getLogger(__name__)

DispatchStatus = Literal["sent", "failed", "opted_out"]


@dataclass(frozen=True, slots=True)
class DispatchResult:
    status: DispatchStatus
    provider_msg_id: str | None = None
    error_code: str | None = None
    token_suffix: str | None = None


class DispatchService:
    def __init__(
        self,
        core_session: AsyncSession,
        identity_service: IdentityService,
        token_service: TokenService,
        provider: WhatsAppProvider,
        settings: Settings,
    ) -> None:
        self.core_session = core_session
        self.identity_service = identity_service
        self.token_service = token_service
        self.provider = provider
        self.template_name = settings.whatsapp_template_name

    async def dispatch_questionnaire(
        self,
        athlete_id: UUID,
        questionnaire_id: UUID,
        session_date: date,
        session_id: UUID | None = None,
    ) -> DispatchResult:
        if not await self._has_optin(athlete_id):
            result = DispatchResult(status="opted_out")
            await self._record(
                athlete_id,
                questionnaire_id,
                session_date,
                session_id,
                result,
            )
            return result

        # Contact opt-in is necessary but never sufficient for special-category
        # data. Keep this check before identity lookup and token issuance so an
        # incomplete legal gate cannot even resolve the phone number.
        try:
            await ConsentService(self.core_session).require_consent(athlete_id)
        except ConsentError:
            result = DispatchResult(
                status="failed",
                error_code="processing_consent_required",
            )
            await self._record(
                athlete_id,
                questionnaire_id,
                session_date,
                session_id,
                result,
            )
            return result

        phone_e164 = await self.identity_service.resolve_phone(athlete_id)
        if phone_e164 is None:
            result = DispatchResult(status="failed", error_code="identity_not_found")
            await self._record(
                athlete_id,
                questionnaire_id,
                session_date,
                session_id,
                result,
            )
            return result

        token = await self.token_service.issue(
            athlete_id,
            questionnaire_id,
            session_date,
            session_id,
        )
        suffix = token_suffix(token)
        link = f"https://form.nextgoal/{token}"
        try:
            provider_result = await self.provider.send_template(
                phone_e164,
                self.template_name,
                {"1": link},
            )
        except Exception:  # Provider exceptions must not leak PII or token data.
            provider_result = ProviderResult(
                status="failed",
                error_code="provider_exception",
            )
        result = DispatchResult(
            status=provider_result.status,
            provider_msg_id=provider_result.provider_msg_id,
            error_code=provider_result.error_code,
            token_suffix=suffix,
        )
        await self._record(
            athlete_id,
            questionnaire_id,
            session_date,
            session_id,
            result,
        )
        return result

    async def _has_optin(self, athlete_id: UUID) -> bool:
        return bool(
            (
                await self.core_session.execute(
                    text(
                        """
                        SELECT EXISTS (
                          SELECT 1
                          FROM core.consent
                          WHERE athlete_id = :athlete_id
                            AND type = CAST(:consent_type AS core.consent_type)
                            AND withdrawn_at IS NULL
                        )
                        """
                    ),
                    {
                        "athlete_id": athlete_id,
                        "consent_type": ConsentType.WHATSAPP_OPTIN.value,
                    },
                )
            ).scalar_one()
        )

    async def _record(
        self,
        athlete_id: UUID,
        questionnaire_id: UUID,
        session_date: date,
        session_id: UUID | None,
        result: DispatchResult,
    ) -> None:
        await self.core_session.execute(
            text(
                """
                INSERT INTO core.whatsapp_dispatch_log
                  (athlete_id, questionnaire_id, token_suffix, provider,
                   provider_msg_id, status, error_code, session_date,
                   session_id)
                VALUES
                  (:athlete_id, :questionnaire_id, :token_suffix, :provider,
                   :provider_msg_id, CAST(:status AS core.dispatch_status),
                   :error_code, :session_date, CAST(:session_id AS uuid))
                """
            ),
            {
                "athlete_id": athlete_id,
                "questionnaire_id": questionnaire_id,
                "token_suffix": result.token_suffix,
                "provider": self.provider.name,
                "provider_msg_id": result.provider_msg_id,
                "status": result.status,
                "error_code": result.error_code,
                "session_date": session_date,
                "session_id": session_id,
            },
        )
        logger.info(
            "WhatsApp dispatch athlete_id=%s provider=%s status=%s token_suffix=%s",
            athlete_id,
            self.provider.name,
            result.status,
            result.token_suffix,
        )
