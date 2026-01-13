"""
WhatsApp Conversation State Machine for Wellness Check-in

Handles multi-step wellness data collection via WhatsApp messages.
"""
import logging
from datetime import date, datetime
from enum import Enum
from typing import Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.wellness import WellnessData
from app.models.player import Player
from .templates import (
    WELLNESS_TEMPLATES,
    format_wellness_confirmation,
    get_wellness_emoji,
    get_sleep_emoji,
    get_soreness_emoji
)

logger = logging.getLogger(__name__)


class ConversationState(str, Enum):
    """States in the wellness check-in conversation flow."""
    IDLE = "idle"
    AWAITING_WELLNESS = "awaiting_wellness"
    AWAITING_SLEEP = "awaiting_sleep"
    AWAITING_SORENESS = "awaiting_soreness"
    COMPLETE = "complete"


class WellnessConversation:
    """
    State machine for collecting wellness data via WhatsApp.

    Flow:
    1. Ask: "Come ti senti oggi?" (wellness 1-10)
    2. Ask: "Quante ore hai dormito?" (sleep hours)
    3. Ask: "Hai dolori muscolari?" (soreness 1-10)
    4. Confirm and save data
    """

    def __init__(
        self,
        player_id: UUID,
        organization_id: UUID,
        phone: str,
        db: AsyncSession
    ):
        """
        Initialize conversation.

        Args:
            player_id: Player UUID
            organization_id: Organization UUID (for multi-tenancy)
            phone: Player's phone number
            db: Database session
        """
        self.player_id = player_id
        self.organization_id = organization_id
        self.phone = phone
        self.db = db
        self.state = ConversationState.IDLE
        self.collected_data = {}

    async def start(self) -> str:
        """
        Start the wellness check-in conversation.

        Returns:
            Initial message to send
        """
        # Get player name
        result = await self.db.execute(
            select(Player).where(Player.id == self.player_id)
        )
        player = result.scalar_one_or_none()

        name = player.first_name if player else ""

        self.state = ConversationState.AWAITING_WELLNESS
        return WELLNESS_TEMPLATES["morning_checkin"].format(name=name)

    async def process_message(self, message: str) -> Tuple[str, bool]:
        """
        Process incoming message based on current state.

        Args:
            message: User message text

        Returns:
            Tuple of (response_message, is_complete)
        """
        message = message.strip()

        # Handle commands
        if message.lower() in ['help', 'aiuto', '?']:
            return (WELLNESS_TEMPLATES["help"], False)

        if message.lower() in ['start', 'inizia']:
            return (await self.start(), False)

        # Process based on current state
        if self.state == ConversationState.AWAITING_WELLNESS:
            return await self._process_wellness(message)

        elif self.state == ConversationState.AWAITING_SLEEP:
            return await self._process_sleep(message)

        elif self.state == ConversationState.AWAITING_SORENESS:
            return await self._process_soreness(message)

        elif self.state == ConversationState.IDLE:
            return (WELLNESS_TEMPLATES["unknown_command"], False)

        else:
            return ("Errore interno. Scrivi 'start' per ricominciare.", False)

    async def _process_wellness(self, message: str) -> Tuple[str, bool]:
        """Process wellness score input (step 1)."""
        try:
            value = int(message)

            if 1 <= value <= 10:
                self.collected_data["wellness_score"] = value
                self.state = ConversationState.AWAITING_SLEEP
                return (WELLNESS_TEMPLATES["ask_sleep"], False)
            else:
                return (
                    WELLNESS_TEMPLATES["number_out_of_range"].format(
                        min_val=1, max_val=10
                    ),
                    False
                )

        except ValueError:
            return (WELLNESS_TEMPLATES["invalid_number"], False)

    async def _process_sleep(self, message: str) -> Tuple[str, bool]:
        """Process sleep hours input (step 2)."""
        try:
            # Accept both comma and dot as decimal separator
            message = message.replace(',', '.')
            value = float(message)

            if 0 <= value <= 24:
                self.collected_data["sleep_hours"] = value
                self.state = ConversationState.AWAITING_SORENESS
                return (WELLNESS_TEMPLATES["ask_soreness"], False)
            else:
                return (
                    WELLNESS_TEMPLATES["number_out_of_range"].format(
                        min_val=0, max_val=24
                    ),
                    False
                )

        except ValueError:
            return (
                "Per favore inserisci un numero valido (es: 7 o 7.5)",
                False
            )

    async def _process_soreness(self, message: str) -> Tuple[str, bool]:
        """Process muscle soreness input (step 3) and complete."""
        try:
            value = int(message)

            if 1 <= value <= 10:
                self.collected_data["muscle_soreness"] = value
                self.state = ConversationState.COMPLETE

                # Save data to database
                await self._save_wellness_data()

                # Generate confirmation message
                confirmation = await self._generate_confirmation()

                return (confirmation, True)
            else:
                return (
                    WELLNESS_TEMPLATES["number_out_of_range"].format(
                        min_val=1, max_val=10
                    ),
                    False
                )

        except ValueError:
            return (WELLNESS_TEMPLATES["invalid_number"], False)

    async def _save_wellness_data(self) -> None:
        """Save collected wellness data to database."""
        try:
            # Map wellness score to fatigue (inverse scale)
            wellness_score = self.collected_data["wellness_score"]
            fatigue_rating = 11 - wellness_score  # 10 -> 1, 1 -> 10

            wellness = WellnessData(
                player_id=self.player_id,
                organization_id=self.organization_id,
                date=date.today(),
                sleep_hours=self.collected_data["sleep_hours"],
                sleep_quality=self._estimate_sleep_quality(
                    self.collected_data["sleep_hours"]
                ),
                doms_rating=self.collected_data["muscle_soreness"],
                fatigue_rating=fatigue_rating,
                source="whatsapp"  # NEW field from migration
            )

            self.db.add(wellness)
            await self.db.commit()

            logger.info(
                f"Wellness data saved for player {self.player_id} "
                f"from WhatsApp conversation"
            )

        except Exception as e:
            logger.error(f"Failed to save wellness data: {e}")
            await self.db.rollback()
            raise

    async def _generate_confirmation(self) -> str:
        """Generate confirmation message with recommendation."""
        wellness = self.collected_data["wellness_score"]
        sleep = self.collected_data["sleep_hours"]
        soreness = self.collected_data["muscle_soreness"]

        # Generate simple recommendation
        recommendation = self._generate_recommendation(wellness, sleep, soreness)

        return format_wellness_confirmation(
            wellness=wellness,
            sleep=sleep,
            soreness=soreness,
            date=date.today().strftime("%d/%m/%Y"),
            recommendation=recommendation
        )

    @staticmethod
    def _estimate_sleep_quality(hours: float) -> int:
        """
        Estimate sleep quality (1-5) based on hours.

        Args:
            hours: Sleep hours

        Returns:
            Quality rating 1-5
        """
        if hours < 5:
            return 1
        elif hours < 6:
            return 2
        elif hours < 7:
            return 3
        elif hours <= 9:
            return 5  # Optimal
        else:
            return 4  # Too much sleep

    @staticmethod
    def _generate_recommendation(
        wellness: int,
        sleep: float,
        soreness: int
    ) -> str:
        """
        Generate simple recommendation based on collected data.

        Args:
            wellness: Wellness score (1-10)
            sleep: Sleep hours
            soreness: Muscle soreness (1-10)

        Returns:
            Recommendation text in Italian
        """
        warnings = []

        # Check wellness
        if wellness <= 5:
            warnings.append("benessere basso")

        # Check sleep
        if sleep < 6:
            warnings.append("poco sonno")
        elif sleep < 7:
            warnings.append("sonno sotto-ottimale")

        # Check soreness
        if soreness >= 7:
            warnings.append("dolori muscolari elevati")

        # Generate recommendation
        if len(warnings) >= 2:
            return (
                f"⚠️ Attenzione: {', '.join(warnings)}. "
                "Considera un allenamento più leggero oggi."
            )
        elif len(warnings) == 1:
            return f"💡 {warnings[0].capitalize()}. Monitora durante l'allenamento."
        else:
            if wellness >= 8 and sleep >= 7 and soreness <= 3:
                return "🌟 Ottima condizione! Pronti per una grande sessione!"
            else:
                return "👍 Buona condizione. Continua così!"

    def reset(self) -> None:
        """Reset conversation state."""
        self.state = ConversationState.IDLE
        self.collected_data = {}

    def is_complete(self) -> bool:
        """Check if conversation is complete."""
        return self.state == ConversationState.COMPLETE

    def get_progress(self) -> str:
        """Get current progress (for debugging/logging)."""
        progress_map = {
            ConversationState.IDLE: "0/3",
            ConversationState.AWAITING_WELLNESS: "0/3",
            ConversationState.AWAITING_SLEEP: "1/3",
            ConversationState.AWAITING_SORENESS: "2/3",
            ConversationState.COMPLETE: "3/3"
        }
        return progress_map.get(self.state, "unknown")


# Conversation timeout (minutes)
CONVERSATION_TIMEOUT_MINUTES = 30


async def get_or_create_conversation(
    player_id: UUID,
    organization_id: UUID,
    phone: str,
    db: AsyncSession,
    conversations_cache: dict
) -> WellnessConversation:
    """
    Get existing conversation or create new one.

    Args:
        player_id: Player UUID
        organization_id: Organization UUID
        phone: Phone number (cache key)
        db: Database session
        conversations_cache: In-memory cache of active conversations

    Returns:
        WellnessConversation instance
    """
    # Check cache
    if phone in conversations_cache:
        conv = conversations_cache[phone]

        # Check if conversation is still valid (not timed out)
        # TODO: Implement timeout check with Redis or database

        return conv

    # Create new conversation
    conv = WellnessConversation(
        player_id=player_id,
        organization_id=organization_id,
        phone=phone,
        db=db
    )

    conversations_cache[phone] = conv
    return conv


def cleanup_completed_conversations(conversations_cache: dict) -> None:
    """
    Remove completed conversations from cache.

    Args:
        conversations_cache: In-memory cache dict
    """
    to_remove = [
        phone for phone, conv in conversations_cache.items()
        if conv.is_complete()
    ]

    for phone in to_remove:
        del conversations_cache[phone]

    if to_remove:
        logger.info(f"Cleaned up {len(to_remove)} completed conversations")
