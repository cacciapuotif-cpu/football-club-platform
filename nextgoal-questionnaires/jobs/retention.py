"""Scheduled, idempotent retention for pseudonymised questionnaire data."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from sqlalchemy import create_engine, text

from app.config import get_settings
from jobs.scoring import _sync_database_url

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class RetentionResult:
    responses_deleted: int
    derived_scores_deleted: int


def run_retention(
    retention_days: int | None = None,
    derived_score_retention_days: int | None = None,
) -> RetentionResult:
    """Delete only expired rows; response items cascade from their parent."""

    settings = get_settings()
    response_days = retention_days or settings.retention_days
    score_days = derived_score_retention_days or settings.derived_score_retention_days
    if response_days < 1 or score_days < 1:
        raise ValueError("retention periods must be positive")

    engine = create_engine(
        _sync_database_url(settings.database_url),
        pool_pre_ping=True,
        hide_parameters=True,
    )
    try:
        with engine.begin() as connection:
            responses_deleted = connection.execute(
                text(
                    """
                    WITH deleted AS (
                      DELETE FROM core.questionnaire_response
                      WHERE submitted_at < now() - make_interval(days => :days)
                      RETURNING 1
                    )
                    SELECT count(*) FROM deleted
                    """
                ),
                {"days": response_days},
            ).scalar_one()
            derived_scores_deleted = connection.execute(
                text(
                    """
                    WITH deleted AS (
                      DELETE FROM core.derived_score
                      WHERE date < current_date - CAST(:days AS integer)
                      RETURNING 1
                    )
                    SELECT count(*) FROM deleted
                    """
                ),
                {"days": score_days},
            ).scalar_one()
    finally:
        engine.dispose()

    result = RetentionResult(
        responses_deleted=int(responses_deleted),
        derived_scores_deleted=int(derived_scores_deleted),
    )
    logger.info(
        "retention completed responses_deleted=%d retention_days=%d "
        "derived_scores_deleted=%d derived_score_retention_days=%d",
        result.responses_deleted,
        response_days,
        result.derived_scores_deleted,
        score_days,
    )
    return result
