from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class IdentityService:
    """PII boundary: this service must receive an identity-role session only."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def resolve_phone(self, athlete_id: UUID) -> str | None:
        row = (
            await self.session.execute(
                text(
                    """
                    SELECT phone_e164, current_user AS database_role
                    FROM restricted.athlete_identity
                    WHERE athlete_id = :athlete_id
                    """
                ),
                {"athlete_id": athlete_id},
            )
        ).mappings().one_or_none()
        if row is None:
            return None
        if row["database_role"] != "identity_service_role":
            raise PermissionError("identity lookup requires identity_service_role")
        return row["phone_e164"]

    async def erase_identity(self, athlete_id: UUID) -> bool:
        """Remove PII only through the restricted identity trust boundary."""

        database_role = (
            await self.session.execute(text("SELECT current_user"))
        ).scalar_one()
        if database_role != "identity_service_role":
            raise PermissionError("identity erasure requires identity_service_role")
        deleted_id = (
            await self.session.execute(
                text(
                    """
                    DELETE FROM restricted.athlete_identity
                    WHERE athlete_id = :athlete_id
                    RETURNING athlete_id
                    """
                ),
                {"athlete_id": athlete_id},
            )
        ).scalar_one_or_none()
        return deleted_id is not None
