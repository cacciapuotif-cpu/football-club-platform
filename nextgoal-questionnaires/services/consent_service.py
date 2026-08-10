from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import func, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from models.consent import Consent, ConsentType


class ConsentError(Exception):
    """Raised when an athlete lacks consent required for processing."""


class ConsentConflictError(ConsentError):
    """Raised when a withdrawn consent version cannot be reused."""


@dataclass(frozen=True, slots=True)
class ConsentStatus:
    processing: bool
    art9: bool
    guardian: bool


class ConsentService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def grant(
        self,
        athlete_id: UUID,
        type: ConsentType,
        version: str,
    ) -> Consent:
        statement = (
            insert(Consent)
            .values(athlete_id=athlete_id, type=type, version=version)
            .on_conflict_do_nothing(
                index_elements=[Consent.athlete_id, Consent.type, Consent.version]
            )
            .returning(Consent.consent_id)
        )
        consent_id = (await self.session.execute(statement)).scalar_one_or_none()
        if consent_id is not None:
            consent = await self.session.get(Consent, consent_id)
            if consent is None:  # pragma: no cover - protected by RETURNING
                raise RuntimeError("inserted consent could not be reloaded")
            return consent

        existing = (
            await self.session.execute(
                select(Consent).where(
                    Consent.athlete_id == athlete_id,
                    Consent.type == type,
                    Consent.version == version,
                )
            )
        ).scalar_one()
        if existing.withdrawn_at is not None:
            raise ConsentConflictError(
                "withdrawn consent versions are immutable; use a new version"
            )
        return existing

    async def withdraw(self, athlete_id: UUID, type: ConsentType) -> None:
        await self.session.execute(
            update(Consent)
            .where(
                Consent.athlete_id == athlete_id,
                Consent.type == type,
                Consent.withdrawn_at.is_(None),
            )
            .values(withdrawn_at=func.now())
        )

    async def status(self, athlete_id: UUID) -> ConsentStatus:
        active_types = set(
            (
                await self.session.execute(
                    select(Consent.type).where(
                        Consent.athlete_id == athlete_id,
                        Consent.withdrawn_at.is_(None),
                    )
                )
            ).scalars()
        )
        return ConsentStatus(
            processing=ConsentType.PROCESSING in active_types,
            art9=ConsentType.ART9_SPECIAL in active_types,
            guardian=ConsentType.MINOR_GUARDIAN in active_types,
        )

    async def is_minor(self, athlete_id: UUID) -> bool:
        result = await self.session.execute(
            text(
                """
                SELECT birth_year >= extract(year from now())::int - 18
                FROM core.athlete
                WHERE athlete_id = :athlete_id
                """
            ),
            {"athlete_id": athlete_id},
        )
        value = result.scalar_one_or_none()
        if value is None:
            raise ConsentError(f"athlete {athlete_id} does not exist")
        return bool(value)

    async def require_consent(self, athlete_id: UUID) -> None:
        status = await self.status(athlete_id)
        if not status.processing or not status.art9:
            raise ConsentError("missing processing or art9_special consent")
        if await self.is_minor(athlete_id) and not status.guardian:
            raise ConsentError("missing minor_guardian consent")
