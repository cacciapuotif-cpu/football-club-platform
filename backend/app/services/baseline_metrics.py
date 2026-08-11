"""Fail-closed access to server-computed athlete baseline metrics."""

import asyncio
from collections.abc import Iterable
from datetime import date
from uuid import UUID

from app.schemas.baseline import AthleteBaselineMetrics, MetricVsBaseline
from app.services.questionnaires_bff import QuestionnairesBffClient
from fastapi import HTTPException
from pydantic import ValidationError

CORE_METRIC_CODES = (
    "wellness_index",
    "srpe_load",
    "external_load_distance",
    "sprint_distance",
)


def no_data_metrics(athlete_id: UUID, as_of: date) -> AthleteBaselineMetrics:
    return AthleteBaselineMetrics(
        athlete_id=athlete_id,
        as_of=as_of,
        metrics=[
            MetricVsBaseline(
                code=code,
                current=None,
                baseline_mean=None,
                baseline_sd=None,
                z=None,
                vs_normal=None,
                baseline_ready=False,
            )
            for code in CORE_METRIC_CODES
        ],
    )


async def read_metrics_fail_closed(
    client: QuestionnairesBffClient,
    *,
    athlete_id: UUID,
    actor_id: UUID,
    as_of: date,
) -> AthleteBaselineMetrics:
    """Return honest no-data states when the isolated producer is unavailable."""

    try:
        payload = await client.metrics(athlete_id, actor_id, as_of=as_of)
        result = AthleteBaselineMetrics.model_validate(payload)
        if result.athlete_id != athlete_id or result.as_of != as_of:
            return no_data_metrics(athlete_id, as_of)
        return result
    except (HTTPException, ValidationError, TypeError, ValueError):
        return no_data_metrics(athlete_id, as_of)


async def read_metrics_many_fail_closed(
    client: QuestionnairesBffClient,
    *,
    requests: Iterable[tuple[UUID, date]],
    actor_id: UUID,
    max_concurrency: int = 8,
) -> list[AthleteBaselineMetrics]:
    """Read a page of metrics without creating an unbounded upstream fan-out."""

    semaphore = asyncio.Semaphore(max(1, max_concurrency))

    async def read_one(
        athlete_id: UUID, as_of: date
    ) -> AthleteBaselineMetrics:
        async with semaphore:
            return await read_metrics_fail_closed(
                client,
                athlete_id=athlete_id,
                actor_id=actor_id,
                as_of=as_of,
            )

    return await asyncio.gather(
        *(read_one(athlete_id, as_of) for athlete_id, as_of in requests)
    )
