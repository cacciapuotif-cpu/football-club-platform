"""
EAV Mapping Service - Sync questionnaire responses to EAV wellness metrics.

Maps psychological questionnaire answers to WellnessMetric records for:
- Analytics dashboards
- ML model features
- Historical tracking
"""

import logging
from datetime import datetime, date
from typing import List, Dict, Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.wellness_eav import WellnessSession, WellnessMetric
from app.models.questionnaires import (
    QuestionnaireResponse,
    QuestionnaireAnswer,
    QuestionnaireItem,
)

logger = logging.getLogger(__name__)


# Mapping from questionnaire item codes to EAV metric keys
PSYCHOLOGICAL_MAPPING = {
    # Psychological assessment codes
    "MOOD": "psych_mood",
    "STRESS": "psych_stress",
    "CONFIDENCE": "psych_confidence",
    "MOTIVATION": "psych_motivation",
    "ANXIETY": "psych_anxiety",
    "FOCUS": "psych_focus",
    "MENTAL_FATIGUE": "psych_mental_fatigue",

    # Additional wellness codes
    "SLEEP_QUALITY": "sleep_quality",
    "SLEEP_HOURS": "sleep_hours",
    "ENERGY_LEVEL": "psych_energy",
    "RECOVERY_FEELING": "psych_recovery",
}


class EavMappingService:
    """Service for mapping questionnaire responses to EAV wellness metrics."""

    @staticmethod
    async def sync_psychological_metrics(
        db: AsyncSession,
        player_id: UUID,
        questionnaire_id: UUID,
        answers: List[Dict[str, Any]],
        date_ref: datetime,
    ) -> WellnessSession:
        """
        Sync psychological questionnaire answers to EAV wellness metrics.

        Creates a WellnessSession for the date and maps all answers to
        WellnessMetric records using the PSYCHOLOGICAL_MAPPING.

        Args:
            db: Database session
            player_id: Player UUID
            questionnaire_id: Questionnaire UUID (for metadata)
            answers: List of answer dicts with item_id, value_str, value_num
            date_ref: Reference date for the wellness session

        Returns:
            Created or updated WellnessSession
        """
        # Extract date from datetime
        session_date = date_ref.date() if isinstance(date_ref, datetime) else date_ref

        # Get or create wellness session for this player/date
        stmt = select(WellnessSession).where(
            WellnessSession.player_id == player_id,
            WellnessSession.date == session_date,
        )
        result = await db.execute(stmt)
        wellness_session = result.scalar_one_or_none()

        if not wellness_session:
            # Create new wellness session
            wellness_session = WellnessSession(
                player_id=player_id,
                date=session_date,
                organization_id=None,  # Will be set by trigger or query
            )
            db.add(wellness_session)
            await db.flush()

            logger.info(f"Created new WellnessSession {wellness_session.id} for player {player_id} on {session_date}")

        # Fetch questionnaire items to get codes
        item_ids = [ans["item_id"] for ans in answers]
        stmt = select(QuestionnaireItem).where(QuestionnaireItem.id.in_(item_ids))
        result = await db.execute(stmt)
        items = {item.id: item for item in result.scalars().all()}

        # Map answers to wellness metrics
        metrics_created = 0
        metrics_skipped = 0

        for answer in answers:
            item_id = answer["item_id"]
            item = items.get(item_id)

            if not item:
                logger.warning(f"QuestionnaireItem {item_id} not found")
                metrics_skipped += 1
                continue

            # Check if item code is mappable
            metric_key = PSYCHOLOGICAL_MAPPING.get(item.code)

            if not metric_key:
                logger.debug(f"Item code '{item.code}' not in PSYCHOLOGICAL_MAPPING, skipping")
                metrics_skipped += 1
                continue

            # Extract value (prefer value_num for numerical data)
            metric_value = answer.get("value_num")
            if metric_value is None:
                # Try to parse value_str as number
                value_str = answer.get("value_str")
                if value_str:
                    try:
                        metric_value = float(value_str)
                    except ValueError:
                        logger.warning(f"Cannot convert '{value_str}' to number for {metric_key}")
                        metrics_skipped += 1
                        continue
                else:
                    metrics_skipped += 1
                    continue

            # Determine unit based on input type
            unit = "score"  # Default
            if item.input_type == "scale_1_10":
                unit = "scale_1_10"
            elif item.input_type == "scale_1_5":
                unit = "scale_1_5"
            elif item.input_type == "boolean":
                unit = "boolean"

            # Check if metric already exists for this session
            stmt = select(WellnessMetric).where(
                WellnessMetric.wellness_session_id == wellness_session.id,
                WellnessMetric.metric_key == metric_key,
            )
            result = await db.execute(stmt)
            existing_metric = result.scalar_one_or_none()

            if existing_metric:
                # Update existing metric
                existing_metric.metric_value = metric_value
                existing_metric.unit = unit
                existing_metric.validity = "valid"
                logger.debug(f"Updated existing WellnessMetric {metric_key} = {metric_value}")
            else:
                # Create new metric
                metric = WellnessMetric(
                    wellness_session_id=wellness_session.id,
                    metric_key=metric_key,
                    metric_value=metric_value,
                    unit=unit,
                    validity="valid",
                )
                db.add(metric)
                metrics_created += 1
                logger.debug(f"Created WellnessMetric {metric_key} = {metric_value}")

        await db.flush()

        logger.info(
            f"Synced {metrics_created} psychological metrics to WellnessSession {wellness_session.id} "
            f"({metrics_skipped} skipped)"
        )

        return wellness_session

    @staticmethod
    async def sync_response_to_eav(
        db: AsyncSession,
        response: QuestionnaireResponse,
    ) -> WellnessSession:
        """
        Sync a complete QuestionnaireResponse to EAV.

        Convenience method that loads answers and calls sync_psychological_metrics.

        Args:
            db: Database session
            response: QuestionnaireResponse object (with answers loaded)

        Returns:
            Created or updated WellnessSession
        """
        # Load answers if not already loaded
        await db.refresh(response, ["answers"])

        # Convert answers to dict format
        answers_data = [
            {
                "item_id": answer.item_id,
                "value_str": answer.value_str,
                "value_num": answer.value_num,
            }
            for answer in response.answers
        ]

        # Sync to EAV
        return await EavMappingService.sync_psychological_metrics(
            db=db,
            player_id=response.player_id,
            questionnaire_id=response.questionnaire_id,
            answers=answers_data,
            date_ref=response.submitted_at,
        )


# Convenience function
async def sync_psychological_metrics(*args, **kwargs):
    """Convenience function for syncing psychological metrics."""
    return await EavMappingService.sync_psychological_metrics(*args, **kwargs)


async def sync_response_to_eav(*args, **kwargs):
    """Convenience function for syncing response to EAV."""
    return await EavMappingService.sync_response_to_eav(*args, **kwargs)
