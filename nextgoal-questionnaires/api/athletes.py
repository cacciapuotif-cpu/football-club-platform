from datetime import date, datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import StaffPrincipal, require_staff
from api.dependencies import get_core_session, get_database_resources
from db.engine import DatabaseResources
from services.identity_service import IdentityService

router = APIRouter(prefix="/athletes", tags=["athletes"])


class ResponseItemRead(BaseModel):
    code: str
    value_num: Decimal | None
    value_text: str | None


class AthleteResponseRead(BaseModel):
    response_id: UUID
    questionnaire_code: str
    version: str
    session_date: date
    submitted_at: datetime
    channel: str
    answers: list[ResponseItemRead]


class ErasureResult(BaseModel):
    athlete_id: UUID
    identity_deleted: bool
    core_deleted: bool
    full: bool


async def _write_access_audit(
    session: AsyncSession,
    *,
    actor_id: str,
    athlete_id: UUID,
    response_ids: list[UUID],
    context: str,
) -> None:
    rows = response_ids or [None]
    await session.execute(
        text(
            """
            INSERT INTO audit.data_access_log
              (actor_id, action, athlete_id, response_id, context)
            VALUES
              (:actor_id, 'read', :athlete_id, :response_id, :context)
            """
        ),
        [
            {
                "actor_id": actor_id,
                "athlete_id": athlete_id,
                "response_id": response_id,
                "context": context,
            }
            for response_id in rows
        ],
    )


@router.get("/{athlete_id}/responses", response_model=list[AthleteResponseRead])
async def read_responses(
    athlete_id: UUID,
    staff: Annotated[StaffPrincipal, Depends(require_staff)],
    session: Annotated[AsyncSession, Depends(get_core_session)],
) -> list[AthleteResponseRead]:
    rows = list(
        (
            await session.execute(
                text(
                    """
                    SELECT qr.id AS response_id, questionnaire.code,
                           qr.version, qr.session_date, qr.submitted_at,
                           qr.channel::text AS channel, question.code AS item_code,
                           item.value_num, item.value_text
                    FROM core.questionnaire_response AS qr
                    JOIN core.questionnaire AS questionnaire
                      ON questionnaire.id = qr.questionnaire_id
                    LEFT JOIN core.response_item AS item
                      ON item.response_id = qr.id
                    LEFT JOIN core.question AS question
                      ON question.id = item.question_id
                    WHERE qr.athlete_id = :athlete_id
                    ORDER BY qr.submitted_at DESC, qr.id, question.ord, question.id
                    """
                ),
                {"athlete_id": athlete_id},
            )
        ).mappings()
    )

    grouped: dict[UUID, dict] = {}
    for row in rows:
        response_id = row["response_id"]
        response = grouped.setdefault(
            response_id,
            {
                "response_id": response_id,
                "questionnaire_code": row["code"],
                "version": row["version"],
                "session_date": row["session_date"],
                "submitted_at": row["submitted_at"],
                "channel": row["channel"],
                "answers": [],
            },
        )
        if row["item_code"] is not None:
            response["answers"].append(
                {
                    "code": row["item_code"],
                    "value_num": row["value_num"],
                    "value_text": row["value_text"],
                }
            )

    context = "/athletes/{athlete_id}/responses"
    await _write_access_audit(
        session,
        actor_id=staff.actor_id,
        athlete_id=athlete_id,
        response_ids=list(grouped),
        context=context,
    )
    return [AthleteResponseRead.model_validate(response) for response in grouped.values()]


@router.delete("/{athlete_id}", response_model=ErasureResult)
async def erase_athlete(
    athlete_id: UUID,
    staff: Annotated[StaffPrincipal, Depends(require_staff)],
    resources: Annotated[DatabaseResources, Depends(get_database_resources)],
    full: Annotated[bool, Query()] = False,
) -> ErasureResult:
    # Commit the privacy-preserving PII deletion first. If the optional core
    # cascade later fails, the identity link is still severed and full erasure
    # can be retried safely.
    async with resources.sessions.identity() as identity_session:
        async with identity_session.begin():
            identity_deleted = await IdentityService(identity_session).erase_identity(
                athlete_id
            )

    core_deleted = False
    async with resources.sessions.core() as core_session:
        async with core_session.begin():
            if full:
                core_deleted = (
                    (
                        await core_session.execute(
                            text(
                                """
                                DELETE FROM core.athlete
                                WHERE athlete_id = :athlete_id
                                RETURNING athlete_id
                                """
                            ),
                            {"athlete_id": athlete_id},
                        )
                    ).scalar_one_or_none()
                    is not None
                )
            await core_session.execute(
                text(
                    """
                    INSERT INTO audit.data_access_log
                      (actor_id, action, athlete_id, response_id, context)
                    VALUES
                      (:actor_id, :action, :athlete_id, NULL, :context)
                    """
                ),
                {
                    "actor_id": staff.actor_id,
                    "action": "erasure_full" if full else "erasure_identity",
                    "athlete_id": athlete_id,
                    "context": "DELETE /athletes/{athlete_id}",
                },
            )

    return ErasureResult(
        athlete_id=athlete_id,
        identity_deleted=identity_deleted,
        core_deleted=core_deleted,
        full=full,
    )
