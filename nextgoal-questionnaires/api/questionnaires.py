from __future__ import annotations

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import StaffPrincipal, require_bff_reader
from api.dependencies import get_core_session

router = APIRouter(prefix="/questionnaires", tags=["questionnaires"])


class CatalogQuestionRead(BaseModel):
    code: str
    text: str
    scale: str
    min: float | None
    max: float | None
    reverse_scored: bool
    order: int


class QuestionnaireCatalogRead(BaseModel):
    id: UUID
    code: str
    name: str
    type: str
    version: str
    is_active: bool
    questions: list[CatalogQuestionRead]


class DispatchCapabilityRead(BaseModel):
    channel: Literal["whatsapp"] = "whatsapp"
    provider: str
    status: Literal["ready", "disabled", "misconfigured", "test_only"]
    template_configured: bool
    required_consents: list[str]


@router.get("/catalog", response_model=list[QuestionnaireCatalogRead])
async def questionnaire_catalog(
    _staff: Annotated[StaffPrincipal, Depends(require_bff_reader)],
    session: Annotated[AsyncSession, Depends(get_core_session)],
) -> list[QuestionnaireCatalogRead]:
    """Return definitions only; raw responses never cross this contract."""

    rows = list(
        (
            await session.execute(
                text(
                    """
                    SELECT questionnaire.id, questionnaire.code,
                           questionnaire.name, questionnaire.type::text AS type,
                           questionnaire.version, questionnaire.is_active,
                           question.code AS question_code,
                           question.text AS question_text,
                           question.scale::text AS scale,
                           question.min, question.max,
                           question.reverse_scored, question.ord
                    FROM core.questionnaire AS questionnaire
                    LEFT JOIN core.question AS question
                      ON question.questionnaire_id = questionnaire.id
                    WHERE questionnaire.is_active
                    ORDER BY CASE questionnaire.code
                               WHEN 'daily_wellness' THEN 1
                               WHEN 'srpe' THEN 2
                               ELSE 3
                             END,
                             questionnaire.code, questionnaire.version,
                             question.ord, question.id
                    """
                )
            )
        ).mappings()
    )

    definitions: dict[UUID, QuestionnaireCatalogRead] = {}
    for row in rows:
        questionnaire = definitions.get(row["id"])
        if questionnaire is None:
            questionnaire = QuestionnaireCatalogRead(
                id=row["id"],
                code=row["code"],
                name=row["name"],
                type=row["type"],
                version=row["version"],
                is_active=row["is_active"],
                questions=[],
            )
            definitions[row["id"]] = questionnaire
        if row["question_code"] is not None:
            questionnaire.questions.append(
                CatalogQuestionRead(
                    code=row["question_code"],
                    text=row["question_text"],
                    scale=row["scale"],
                    min=float(row["min"]) if row["min"] is not None else None,
                    max=float(row["max"]) if row["max"] is not None else None,
                    reverse_scored=row["reverse_scored"],
                    order=row["ord"],
                )
            )
    return list(definitions.values())


@router.get("/dispatch-capability", response_model=DispatchCapabilityRead)
async def dispatch_capability(
    request: Request,
    _staff: Annotated[StaffPrincipal, Depends(require_bff_reader)],
) -> DispatchCapabilityRead:
    """Expose operational state without credentials, phones or dispatch rows."""

    settings = request.app.state.settings
    provider = settings.whatsapp_provider.strip().lower()
    api_key_present = settings.whatsapp_api_key is not None and bool(
        settings.whatsapp_api_key.get_secret_value()
    )
    template_configured = bool(settings.whatsapp_template_name.strip())
    if provider == "disabled":
        capability_status = "disabled"
    elif provider == "mock":
        capability_status = "test_only"
    elif provider in {"360dialog", "threesixtydialog"}:
        capability_status = (
            "ready" if api_key_present and template_configured else "misconfigured"
        )
    elif provider == "twilio":
        capability_status = (
            "ready"
            if api_key_present
            and template_configured
            and bool(settings.twilio_account_sid)
            and bool(settings.whatsapp_sender)
            else "misconfigured"
        )
    else:
        capability_status = "misconfigured"
    return DispatchCapabilityRead(
        provider=provider,
        status=capability_status,
        template_configured=template_configured,
        required_consents=[
            "processing",
            "art9_special",
            "minor_guardian_if_minor",
            "whatsapp_optin",
        ],
    )
