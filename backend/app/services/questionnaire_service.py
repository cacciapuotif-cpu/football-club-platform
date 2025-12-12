"""
Questionnaire Service - Management of psychological and wellness questionnaires.

Handles:
- Questionnaire creation and management
- Link generation for public forms
- Public form access and submission
- Token validation
"""

import logging
import secrets
from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.questionnaires import (
    Questionnaire,
    QuestionnaireItem,
    QuestionnaireLink,
    QuestionnaireResponse,
    QuestionnaireAnswer,
    InputType,
)
from app.models.player import Player
from app.schemas.questionnaires import (
    QuestionnaireCreate,
    QuestionnaireLinkCreate,
    QuestionnairePublicView,
    QuestionnairePublicItemView,
    PlayerOption,
    QuestionnaireSubmitRequest,
)

logger = logging.getLogger(__name__)


class QuestionnaireService:
    """Service for questionnaire management and public form handling."""

    @staticmethod
    async def create_questionnaire(
        db: AsyncSession,
        payload: QuestionnaireCreate,
        organization_id: UUID,
    ) -> Questionnaire:
        """
        Create a new questionnaire with items.

        Args:
            db: Database session
            payload: QuestionnaireCreate schema
            organization_id: Organization UUID

        Returns:
            Created Questionnaire with items
        """
        # Create questionnaire
        questionnaire = Questionnaire(
            organization_id=organization_id,
            name=payload.name,
            description=payload.description,
            area=payload.area,
            is_active=payload.is_active,
        )

        db.add(questionnaire)
        await db.flush()

        # Create items
        for item_data in payload.items:
            item = QuestionnaireItem(
                questionnaire_id=questionnaire.id,
                label=item_data.label,
                code=item_data.code,
                input_type=item_data.input_type,
                order_index=item_data.order_index,
                help_text=item_data.help_text,
                is_required=item_data.is_required,
            )
            db.add(item)

        await db.flush()

        logger.info(f"Created questionnaire {questionnaire.id} with {len(payload.items)} items")
        return questionnaire

    @staticmethod
    async def list_questionnaires(
        db: AsyncSession,
        organization_id: UUID,
        include_items: bool = True,
    ) -> list[Questionnaire]:
        """
        List all questionnaires for an organization.

        Args:
            db: Database session
            organization_id: Organization UUID
            include_items: Whether to include items in response

        Returns:
            List of Questionnaire objects
        """
        stmt = select(Questionnaire).where(
            Questionnaire.organization_id == organization_id
        ).order_by(Questionnaire.created_at.desc())

        if include_items:
            stmt = stmt.options(selectinload(Questionnaire.items))

        result = await db.execute(stmt)
        questionnaires = result.scalars().all()

        logger.info(f"Retrieved {len(questionnaires)} questionnaires for org {organization_id}")
        return list(questionnaires)

    @staticmethod
    async def get_questionnaire_by_id(
        db: AsyncSession,
        questionnaire_id: UUID,
        organization_id: UUID,
    ) -> Optional[Questionnaire]:
        """Get a questionnaire by ID."""
        stmt = (
            select(Questionnaire)
            .where(
                Questionnaire.id == questionnaire_id,
                Questionnaire.organization_id == organization_id,
            )
            .options(selectinload(Questionnaire.items))
        )

        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    def _generate_token() -> str:
        """Generate a secure random token for public links."""
        return secrets.token_urlsafe(32)

    @staticmethod
    async def create_link(
        db: AsyncSession,
        payload: QuestionnaireLinkCreate,
        organization_id: UUID,
    ) -> QuestionnaireLink:
        """
        Create a public link for a questionnaire.

        Args:
            db: Database session
            payload: QuestionnaireLinkCreate schema
            organization_id: Organization UUID (for validation)

        Returns:
            Created QuestionnaireLink
        """
        # Validate questionnaire exists
        questionnaire = await QuestionnaireService.get_questionnaire_by_id(
            db=db,
            questionnaire_id=payload.questionnaire_id,
            organization_id=organization_id,
        )

        if not questionnaire:
            raise ValueError(f"Questionnaire {payload.questionnaire_id} not found")

        # Validate player_id XOR team_id (not both, not neither)
        if payload.player_id and payload.team_id:
            raise ValueError("Cannot specify both player_id and team_id")

        # Generate token
        token = QuestionnaireService._generate_token()

        # Create link
        link = QuestionnaireLink(
            questionnaire_id=payload.questionnaire_id,
            player_id=payload.player_id,
            team_id=payload.team_id,
            token=token,
            expires_at=payload.expires_at,
            max_uses=payload.max_uses,
        )

        db.add(link)
        await db.flush()

        logger.info(f"Created questionnaire link {link.id} with token (expires: {payload.expires_at})")
        return link

    @staticmethod
    async def get_link_by_token(
        db: AsyncSession,
        token: str,
    ) -> Optional[QuestionnaireLink]:
        """Get a questionnaire link by token."""
        stmt = (
            select(QuestionnaireLink)
            .where(QuestionnaireLink.token == token)
            .options(
                selectinload(QuestionnaireLink.questionnaire).selectinload(Questionnaire.items)
            )
        )

        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    def _is_link_valid(link: QuestionnaireLink) -> tuple[bool, str]:
        """
        Check if a link is still valid.

        Returns:
            (is_valid, error_message)
        """
        from datetime import timezone

        # Check expiration
        if link.expires_at:
            # Make sure we compare timezone-aware datetimes
            now = datetime.now(timezone.utc)
            if link.expires_at < now:
                return False, "Link expired"

        # Check usage limit
        if link.max_uses is not None and link.used_count >= link.max_uses:
            return False, "Link usage limit reached"

        return True, ""

    @staticmethod
    async def get_public_form(
        db: AsyncSession,
        token: str,
    ) -> QuestionnairePublicView:
        """
        Get public form view for athletes (no auth required).

        Args:
            db: Database session
            token: Public link token

        Returns:
            QuestionnairePublicView

        Raises:
            ValueError: If token is invalid, expired, or usage limit reached
        """
        # Get link
        link = await QuestionnaireService.get_link_by_token(db=db, token=token)

        if not link:
            raise ValueError("Invalid token")

        # Validate link
        is_valid, error_msg = QuestionnaireService._is_link_valid(link)
        if not is_valid:
            raise ValueError(error_msg)

        # Build public view
        questionnaire = link.questionnaire

        # Generate player hint if player_id is set
        player_hint = None
        requires_player_selection = False
        available_players = []

        if link.player_id:
            # Link is for specific player
            stmt = select(Player).where(Player.id == link.player_id)
            result = await db.execute(stmt)
            player = result.scalar_one_or_none()
            if player:
                player_hint = f"Hi {player.first_name}, please complete this questionnaire (2 minutes)"
        elif link.team_id:
            # Link is for team - need player selection
            requires_player_selection = True
            stmt = (
                select(Player)
                .where(Player.team_id == link.team_id, Player.is_active == True)
                .order_by(Player.last_name, Player.first_name)
            )
            result = await db.execute(stmt)
            players = result.scalars().all()
            available_players = [
                PlayerOption(
                    id=player.id,
                    name=f"{player.first_name} {player.last_name}",
                )
                for player in players
            ]

        items = [
            QuestionnairePublicItemView(
                id=item.id,
                label=item.label,
                code=item.code,
                input_type=item.input_type,
                order_index=item.order_index,
                help_text=item.help_text,
                is_required=item.is_required,
            )
            for item in sorted(questionnaire.items, key=lambda x: x.order_index)
        ]

        return QuestionnairePublicView(
            name=questionnaire.name,
            description=questionnaire.description,
            area=questionnaire.area,
            player_hint=player_hint,
            requires_player_selection=requires_player_selection,
            available_players=available_players,
            items=items,
        )

    @staticmethod
    async def submit_public_form(
        db: AsyncSession,
        token: str,
        payload: QuestionnaireSubmitRequest,
    ) -> QuestionnaireResponse:
        """
        Submit a public form response (no auth required).

        Args:
            db: Database session
            token: Public link token
            payload: QuestionnaireSubmitRequest with answers

        Returns:
            Created QuestionnaireResponse

        Raises:
            ValueError: If validation fails
        """
        # Get and validate link
        link = await QuestionnaireService.get_link_by_token(db=db, token=token)

        if not link:
            raise ValueError("Invalid token")

        is_valid, error_msg = QuestionnaireService._is_link_valid(link)
        if not is_valid:
            raise ValueError(error_msg)

        # Determine player_id
        player_id = link.player_id
        if not player_id:
            # Link is for team - player_id must be in payload
            if not payload.player_id:
                raise ValueError("player_id is required when link is for team")

            # Validate player belongs to team
            if link.team_id:
                stmt = select(Player).where(
                    Player.id == payload.player_id,
                    Player.team_id == link.team_id,
                    Player.is_active == True,
                )
                result = await db.execute(stmt)
                player = result.scalar_one_or_none()
                if not player:
                    raise ValueError("Invalid player_id or player not in team")

            player_id = payload.player_id

        # Create response
        response = QuestionnaireResponse(
            questionnaire_id=link.questionnaire_id,
            player_id=player_id,
            link_id=link.id,
        )

        db.add(response)
        await db.flush()

        # Create answers
        for answer_data in payload.answers:
            answer = QuestionnaireAnswer(
                response_id=response.id,
                item_id=answer_data.item_id,
                value_str=answer_data.value_str,
                value_num=answer_data.value_num,
            )
            db.add(answer)

        # Update link usage count
        link.used_count += 1
        await db.flush()

        logger.info(
            f"Submitted questionnaire response {response.id} "
            f"for player {player_id} via link {link.id}"
        )

        # Sync psychological metrics to EAV system for analytics/ML
        try:
            from app.services.eav_mapping_service import sync_psychological_metrics

            # Convert payload answers to dict format
            answers_data = [
                {
                    "item_id": answer.item_id,
                    "value_str": answer.value_str,
                    "value_num": answer.value_num,
                }
                for answer in payload.answers
            ]

            wellness_session = await sync_psychological_metrics(
                db=db,
                player_id=player_id,
                questionnaire_id=link.questionnaire_id,
                answers=answers_data,
                date_ref=response.submitted_at,
            )

            logger.info(
                f"Synced response {response.id} to WellnessSession {wellness_session.id}"
            )
        except Exception as e:
            # Don't fail the submission if EAV sync fails
            logger.error(f"Failed to sync response to EAV: {e}")

        return response


# Convenience functions
async def create_questionnaire(*args, **kwargs):
    """Convenience function for creating questionnaires."""
    return await QuestionnaireService.create_questionnaire(*args, **kwargs)


async def create_link(*args, **kwargs):
    """Convenience function for creating links."""
    return await QuestionnaireService.create_link(*args, **kwargs)


async def get_public_form(*args, **kwargs):
    """Convenience function for getting public form."""
    return await QuestionnaireService.get_public_form(*args, **kwargs)


async def submit_public_form(*args, **kwargs):
    """Convenience function for submitting public form."""
    return await QuestionnaireService.submit_public_form(*args, **kwargs)
