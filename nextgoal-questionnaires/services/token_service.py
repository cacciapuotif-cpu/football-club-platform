import logging
import secrets
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class TokenContext:
    athlete_id: UUID
    questionnaire_id: UUID
    session_date: date
    session_id: UUID | None


def token_suffix(token: str) -> str:
    """Return the only token fragment permitted in application logs."""
    return token[-6:]


class TokenService:
    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self.session = session
        self.token_ttl_hours = settings.token_ttl_hours

    async def issue(
        self,
        athlete_id: UUID,
        questionnaire_id: UUID,
        session_date: date,
        session_id: UUID | None = None,
    ) -> str:
        # Serialize concurrent reissues for an athlete. Without this lock, two
        # transactions starting with no open token could both insert a live link.
        await self.session.execute(
            text(
                """
                SELECT athlete_id
                FROM core.athlete
                WHERE athlete_id = :athlete_id
                FOR UPDATE
                """
            ),
            {"athlete_id": athlete_id},
        )
        await self.session.execute(
            text(
                """
                UPDATE core.magic_link_token
                SET used_at = now()
                WHERE athlete_id = :athlete_id
                  AND questionnaire_id = :questionnaire_id
                  AND session_date = :session_date
                  AND session_id IS NOT DISTINCT FROM CAST(:session_id AS uuid)
                  AND used_at IS NULL
                """
            ),
            {
                "athlete_id": athlete_id,
                "questionnaire_id": questionnaire_id,
                "session_date": session_date,
                "session_id": session_id,
            },
        )

        token = secrets.token_hex(32)
        expires_at = datetime.now(UTC) + timedelta(hours=self.token_ttl_hours)
        await self.session.execute(
            text(
                """
                INSERT INTO core.magic_link_token
                  (token, athlete_id, questionnaire_id, session_date, session_id,
                   expires_at)
                VALUES
                  (:token, :athlete_id, :questionnaire_id, :session_date,
                   CAST(:session_id AS uuid), :expires_at)
                """
            ),
            {
                "token": token,
                "athlete_id": athlete_id,
                "questionnaire_id": questionnaire_id,
                "session_date": session_date,
                "session_id": session_id,
                "expires_at": expires_at,
            },
        )
        logger.info("Issued magic-link token_suffix=%s", token_suffix(token))
        return token

    async def validate(self, token: str) -> TokenContext | None:
        row = (
            await self.session.execute(
                text(
                    """
                    SELECT athlete_id, questionnaire_id, session_date, session_id
                    FROM core.magic_link_token
                    WHERE token = :token
                      AND used_at IS NULL
                      AND expires_at > now()
                    """
                ),
                {"token": token},
            )
        ).mappings().one_or_none()
        logger.debug(
            "Validated magic-link token_suffix=%s valid=%s",
            token_suffix(token),
            row is not None,
        )
        if row is None:
            return None
        return TokenContext(
            athlete_id=row["athlete_id"],
            questionnaire_id=row["questionnaire_id"],
            session_date=row["session_date"],
            session_id=row["session_id"],
        )

    async def consume(self, token: str) -> bool:
        consumed_token = (
            await self.session.execute(
                text(
                    """
                    UPDATE core.magic_link_token
                    SET used_at = now()
                    WHERE token = :token
                      AND used_at IS NULL
                    RETURNING token
                    """
                ),
                {"token": token},
            )
        ).scalar_one_or_none()
        consumed = consumed_token is not None
        logger.info(
            "Consumed magic-link token_suffix=%s success=%s",
            token_suffix(token),
            consumed,
        )
        return consumed
