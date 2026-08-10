from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import ENUM
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from models.base import CoreBase


class ConsentType(StrEnum):
    PROCESSING = "processing"
    ART9_SPECIAL = "art9_special"
    MINOR_GUARDIAN = "minor_guardian"
    WHATSAPP_OPTIN = "whatsapp_optin"


CONSENT_TYPE_ENUM = ENUM(
    ConsentType,
    name="consent_type",
    schema="core",
    values_callable=lambda enum: [member.value for member in enum],
    create_type=False,
)


class Consent(CoreBase):
    __tablename__ = "consent"
    __table_args__ = (
        UniqueConstraint("athlete_id", "type", "version"),
        {"schema": "core"},
    )

    consent_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=func.gen_random_uuid(),
    )
    athlete_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("core.athlete.athlete_id", ondelete="CASCADE"),
        nullable=False,
    )
    type: Mapped[ConsentType] = mapped_column(CONSENT_TYPE_ENUM, nullable=False)
    version: Mapped[str] = mapped_column(Text, nullable=False)
    granted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    withdrawn_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
