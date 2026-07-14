"""Questionnaires API router - Protected staff endpoints + Public athlete endpoints."""

import logging
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.database import get_session
from app.dependencies import get_current_user
from app.models.organization import Organization
from app.models.user import User
from app.schemas.questionnaires import (
    QuestionnaireCreate,
    QuestionnaireRead,
    QuestionnaireUpdate,
    QuestionnaireLinkCreate,
    QuestionnaireLinkRead,
    QuestionnairePublicView,
    QuestionnaireSubmitRequest,
    QuestionnaireSubmitResponse,
)
from app.services.questionnaire_service import QuestionnaireService

logger = logging.getLogger(__name__)

router = APIRouter()


async def get_demo_org_id(session: AsyncSession) -> UUID:
    """Organization of the authenticated request (tenant from RLS context)."""
    from sqlalchemy import text as _text
    from fastapi import HTTPException as _HTTPException, status as _status

    result = await session.execute(_text("SELECT current_setting('app.tenant_id', true)"))
    tenant = result.scalar_one_or_none()
    if tenant:
        return UUID(tenant)
    raise _HTTPException(status_code=_status.HTTP_401_UNAUTHORIZED, detail="No tenant context: authentication required.")


# ============================================
# PROTECTED ENDPOINTS (Staff)
# ============================================


@router.post("/", response_model=QuestionnaireRead, status_code=status.HTTP_201_CREATED)
async def create_questionnaire(
    payload: QuestionnaireCreate,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    """
    Create a new questionnaire template (staff only).

    Creates a questionnaire with its items in a single transaction.
    """
    org_id = await get_demo_org_id(session)

    try:
        questionnaire = await QuestionnaireService.create_questionnaire(
            db=session,
            payload=payload,
            organization_id=org_id,
        )

        await session.commit()
        # Explicitly load the items relationship before returning
        await session.refresh(questionnaire, attribute_names=["items"])

        logger.info(f"Created questionnaire {questionnaire.id}")
        return questionnaire

    except Exception as e:
        logger.error(f"Failed to create questionnaire: {e}")
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create questionnaire: {str(e)}",
        )


@router.get("/", response_model=list[QuestionnaireRead])
async def list_questionnaires(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    """
    List all questionnaires for the organization (staff only).
    """
    org_id = await get_demo_org_id(session)

    try:
        questionnaires = await QuestionnaireService.list_questionnaires(
            db=session,
            organization_id=org_id,
            include_items=True,
        )

        return questionnaires

    except Exception as e:
        logger.error(f"Failed to list questionnaires: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve questionnaires: {str(e)}",
        )


@router.get("/{questionnaire_id}", response_model=QuestionnaireRead)
async def get_questionnaire(
    questionnaire_id: UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    """
    Get a specific questionnaire by ID (staff only).
    """
    org_id = await get_demo_org_id(session)

    try:
        questionnaire = await QuestionnaireService.get_questionnaire_by_id(
            db=session,
            questionnaire_id=questionnaire_id,
            organization_id=org_id,
        )

        if not questionnaire:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Questionnaire {questionnaire_id} not found",
            )

        return questionnaire

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get questionnaire {questionnaire_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve questionnaire: {str(e)}",
        )


@router.patch("/{questionnaire_id}", response_model=QuestionnaireRead)
async def update_questionnaire(
    questionnaire_id: UUID,
    payload: QuestionnaireUpdate,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    """
    Update a questionnaire (staff only).

    Note: This endpoint only updates basic info (name, description, area, is_active).
    To modify items, delete and recreate the questionnaire.
    """
    org_id = await get_demo_org_id(session)

    try:
        # Get questionnaire
        questionnaire = await QuestionnaireService.get_questionnaire_by_id(
            db=session,
            questionnaire_id=questionnaire_id,
            organization_id=org_id,
        )

        if not questionnaire:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Questionnaire {questionnaire_id} not found",
            )

        # Update fields
        if payload.name is not None:
            questionnaire.name = payload.name
        if payload.description is not None:
            questionnaire.description = payload.description
        if payload.area is not None:
            questionnaire.area = payload.area
        if payload.is_active is not None:
            questionnaire.is_active = payload.is_active

        await session.commit()
        # Refresh all lazy-loaded attributes including timestamps and items
        await session.refresh(questionnaire)

        logger.info(f"Updated questionnaire {questionnaire.id}")
        return questionnaire

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update questionnaire {questionnaire_id}: {e}")
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update questionnaire: {str(e)}",
        )


@router.post("/links", response_model=QuestionnaireLinkRead, status_code=status.HTTP_201_CREATED)
async def create_questionnaire_link(
    payload: QuestionnaireLinkCreate,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    """
    Generate a public link for a questionnaire (staff only).

    The link can be scoped to:
    - A specific player (player_id)
    - A team (team_id) - all players can use it

    Optional:
    - expires_at: Link expiration date
    - max_uses: Maximum number of submissions
    """
    # Use the current user's organization_id instead of demo org
    org_id = current_user.organization_id

    try:
        link = await QuestionnaireService.create_link(
            db=session,
            payload=payload,
            organization_id=org_id,
        )

        await session.commit()
        await session.refresh(link)

        logger.info(f"Created questionnaire link {link.id} with token: {link.token[:8]}...")
        return link

    except ValueError as e:
        logger.warning(f"Validation error creating link: {e}", exc_info=True)
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Failed to create questionnaire link: {e}", exc_info=True)
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create link: {str(e)}",
        )


# ============================================
# PUBLIC ENDPOINTS (Athletes - No Auth)
# ============================================


@router.get("/public/{token}", response_model=QuestionnairePublicView)
async def get_public_questionnaire(
    token: str,
    session: Annotated[AsyncSession, Depends(get_session)],
):
    """
    Get public questionnaire form (no auth required).

    Athletes access this endpoint via a shareable link to view
    the questionnaire and fill it out.

    Returns:
        QuestionnairePublicView with personalized player hint
    """
    try:
        public_view = await QuestionnaireService.get_public_form(
            db=session,
            token=token,
        )

        return public_view

    except ValueError as e:
        logger.warning(f"Invalid token access: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Failed to get public form: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve form: {str(e)}",
        )


@router.post("/public/{token}/submit", response_model=QuestionnaireSubmitResponse)
async def submit_public_questionnaire(
    token: str,
    payload: QuestionnaireSubmitRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
):
    """
    Submit a public questionnaire response (no auth required).

    Athletes submit their answers via this endpoint.

    The backend will:
    1. Validate the token
    2. Save the response and answers
    3. Update link usage count
    4. (TODO) Sync psychological metrics to EAV system

    Returns:
        Success message with response_id
    """
    try:
        response = await QuestionnaireService.submit_public_form(
            db=session,
            token=token,
            payload=payload,
        )

        await session.commit()

        logger.info(f"Public form submitted: response_id={response.id}")

        return QuestionnaireSubmitResponse(
            success=True,
            message="Grazie! Le tue risposte sono state salvate.",
            response_id=response.id,
        )

    except ValueError as e:
        logger.warning(f"Validation error on submit: {e}")
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Failed to submit public form: {e}")
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to submit form: {str(e)}",
        )
