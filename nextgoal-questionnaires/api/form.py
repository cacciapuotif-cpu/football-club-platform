from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, StrictFloat, StrictInt, StrictStr
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies import get_core_session
from app.config import Settings
from services.consent_service import ConsentError, ConsentService
from services.token_service import TokenContext, TokenService

router = APIRouter(prefix="/form", tags=["form"])

INVALID_LINK_DETAIL = "link non valido o scaduto"
INVALID_ANSWERS_DETAIL = "risposte non valide"


class QuestionDefinitionResponse(BaseModel):
    code: str
    text: str
    scale: str
    min: float | None
    max: float | None


class QuestionnaireDefinitionResponse(BaseModel):
    questionnaire_id: UUID
    code: str
    name: str
    type: str
    version: str
    questions: list[QuestionDefinitionResponse]


class AnswerSubmission(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    value: StrictInt | StrictFloat | StrictStr


class FormSubmission(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answers: list[AnswerSubmission]


class FormSubmissionResponse(BaseModel):
    status: str = "submitted"


@dataclass(frozen=True, slots=True)
class StoredAnswer:
    question_id: UUID
    value_num: Decimal | None
    value_text: str | None


def get_form_token_service(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_core_session)],
) -> TokenService:
    settings: Settings = request.app.state.settings
    return TokenService(session, settings)


async def _load_token_context_after_consume(
    session: AsyncSession,
    token: str,
) -> TokenContext | None:
    row = (
        await session.execute(
            text(
                """
                SELECT athlete_id, questionnaire_id, session_date, session_id
                FROM core.magic_link_token
                WHERE token = :token
                  AND used_at IS NOT NULL
                  AND expires_at > now()
                """
            ),
            {"token": token},
        )
    ).mappings().one_or_none()
    if row is None:
        return None
    return TokenContext(
        athlete_id=row["athlete_id"],
        questionnaire_id=row["questionnaire_id"],
        session_date=row["session_date"],
        session_id=row["session_id"],
    )


async def _load_questionnaire(
    session: AsyncSession,
    questionnaire_id: UUID,
) -> tuple[dict, list[dict]] | None:
    questionnaire = (
        await session.execute(
            text(
                """
                SELECT id, code, name, type::text AS type, version
                FROM core.questionnaire
                WHERE id = :questionnaire_id
                """
            ),
            {"questionnaire_id": questionnaire_id},
        )
    ).mappings().one_or_none()
    if questionnaire is None:
        return None
    questions = list(
        (
            await session.execute(
                text(
                    """
                    SELECT id, code, text, scale::text AS scale, min, max,
                           reverse_scored, ord
                    FROM core.question
                    WHERE questionnaire_id = :questionnaire_id
                    ORDER BY ord, id
                    """
                ),
                {"questionnaire_id": questionnaire_id},
            )
        ).mappings()
    )
    return dict(questionnaire), [dict(question) for question in questions]


def _public_definition(
    questionnaire: dict,
    questions: list[dict],
) -> QuestionnaireDefinitionResponse:
    return QuestionnaireDefinitionResponse(
        questionnaire_id=questionnaire["id"],
        code=questionnaire["code"],
        name=questionnaire["name"],
        type=questionnaire["type"],
        version=questionnaire["version"],
        questions=[
            QuestionDefinitionResponse(
                code=question["code"],
                text=question["text"],
                scale=question["scale"],
                min=float(question["min"]) if question["min"] is not None else None,
                max=float(question["max"]) if question["max"] is not None else None,
            )
            for question in questions
        ],
    )


def _numeric_value(value: object, question: dict) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ValueError(INVALID_ANSWERS_DETAIL)
    try:
        numeric = Decimal(str(value))
    except InvalidOperation as error:
        raise ValueError(INVALID_ANSWERS_DETAIL) from error
    if not numeric.is_finite():
        raise ValueError(INVALID_ANSWERS_DETAIL)
    if question["scale"] == "likert5" and numeric != numeric.to_integral_value():
        raise ValueError(INVALID_ANSWERS_DETAIL)
    if question["min"] is not None and numeric < question["min"]:
        raise ValueError(INVALID_ANSWERS_DETAIL)
    if question["max"] is not None and numeric > question["max"]:
        raise ValueError(INVALID_ANSWERS_DETAIL)
    return numeric


def _validate_answers(
    submitted: list[AnswerSubmission],
    questions: list[dict],
) -> list[StoredAnswer]:
    submitted_by_code: dict[str, AnswerSubmission] = {}
    for answer in submitted:
        if answer.code in submitted_by_code:
            raise ValueError(INVALID_ANSWERS_DETAIL)
        submitted_by_code[answer.code] = answer

    questions_by_code = {question["code"]: question for question in questions}
    if set(submitted_by_code) != set(questions_by_code):
        raise ValueError(INVALID_ANSWERS_DETAIL)

    stored: list[StoredAnswer] = []
    for question in questions:
        value = submitted_by_code[question["code"]].value
        if question["scale"] == "choice":
            if not isinstance(value, str) or not value.strip():
                raise ValueError(INVALID_ANSWERS_DETAIL)
            stored.append(
                StoredAnswer(
                    question_id=question["id"],
                    value_num=None,
                    value_text=value,
                )
            )
            continue
        if question["scale"] not in {"likert5", "cr10", "numeric"}:
            raise ValueError(INVALID_ANSWERS_DETAIL)
        stored.append(
            StoredAnswer(
                question_id=question["id"],
                value_num=_numeric_value(value, question),
                value_text=None,
            )
        )
    return stored


@router.get("/{token}", response_model=QuestionnaireDefinitionResponse)
async def get_form(
    token: str,
    service: Annotated[TokenService, Depends(get_form_token_service)],
) -> QuestionnaireDefinitionResponse:
    context = await service.validate(token)
    if context is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=INVALID_LINK_DETAIL,
        )
    loaded = await _load_questionnaire(service.session, context.questionnaire_id)
    if loaded is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=INVALID_LINK_DETAIL,
        )
    questionnaire, questions = loaded
    return _public_definition(questionnaire, questions)


@router.post(
    "/{token}",
    response_model=FormSubmissionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def submit_form(
    token: str,
    body: FormSubmission,
    service: Annotated[TokenService, Depends(get_form_token_service)],
) -> FormSubmissionResponse:
    if not await service.consume(token):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=INVALID_LINK_DETAIL,
        )

    context = await _load_token_context_after_consume(service.session, token)
    if context is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=INVALID_LINK_DETAIL,
        )

    try:
        await ConsentService(service.session).require_consent(context.athlete_id)
    except ConsentError as error:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="consenso richiesto",
        ) from error

    loaded = await _load_questionnaire(service.session, context.questionnaire_id)
    if loaded is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=INVALID_LINK_DETAIL,
        )
    questionnaire, questions = loaded
    try:
        stored_answers = _validate_answers(body.answers, questions)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=INVALID_ANSWERS_DETAIL,
        ) from error

    try:
        response_id = (
            await service.session.execute(
                text(
                    """
                    INSERT INTO core.questionnaire_response
                      (athlete_id, questionnaire_id, version, session_date,
                       session_id, channel)
                    VALUES
                      (:athlete_id, :questionnaire_id, :version, :session_date,
                       CAST(:session_id AS uuid), 'whatsapp')
                    RETURNING id
                    """
                ),
                {
                    "athlete_id": context.athlete_id,
                    "questionnaire_id": context.questionnaire_id,
                    "version": questionnaire["version"],
                    "session_date": context.session_date,
                    "session_id": context.session_id,
                },
            )
        ).scalar_one()
    except IntegrityError as error:
        if getattr(error.orig, "sqlstate", None) == "23505":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="risposta già inviata",
            ) from error
        raise

    if stored_answers:
        await service.session.execute(
            text(
                """
                INSERT INTO core.response_item
                  (response_id, question_id, value_num, value_text)
                VALUES
                  (:response_id, :question_id, :value_num, :value_text)
                """
            ),
            [
                {
                    "response_id": response_id,
                    "question_id": answer.question_id,
                    "value_num": answer.value_num,
                    "value_text": answer.value_text,
                }
                for answer in stored_answers
            ],
        )
    return FormSubmissionResponse()
