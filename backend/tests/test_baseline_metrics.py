import asyncio
from datetime import date
from uuid import uuid4

import pytest
from app.services.baseline_metrics import (
    read_metrics_fail_closed,
    read_metrics_many_fail_closed,
)
from fastapi import HTTPException


class UnavailableMetricsClient:
    async def metrics(self, *_args, **_kwargs):
        raise HTTPException(status_code=503, detail="private upstream failure")


class ConcurrencyTrackingClient:
    def __init__(self) -> None:
        self.active = 0
        self.maximum = 0

    async def metrics(self, athlete_id, _actor_id, *, as_of):
        self.active += 1
        self.maximum = max(self.maximum, self.active)
        await asyncio.sleep(0)
        self.active -= 1
        return {
            "athlete_id": str(athlete_id),
            "as_of": as_of.isoformat(),
            "metrics": [],
        }


class MismatchedMetricsClient:
    async def metrics(self, _athlete_id, _actor_id, *, as_of):
        return {
            "athlete_id": str(uuid4()),
            "as_of": as_of.isoformat(),
            "metrics": [
                {
                    "code": "wellness_index",
                    "current": 5,
                    "baseline_mean": 3,
                    "baseline_sd": 1,
                    "z": 2,
                    "vs_normal": "above",
                    "baseline_ready": True,
                }
            ],
        }


@pytest.mark.asyncio
async def test_upstream_failure_becomes_explicit_no_data_metrics() -> None:
    athlete_id = uuid4()
    as_of = date(2026, 8, 10)

    result = await read_metrics_fail_closed(
        UnavailableMetricsClient(),
        athlete_id=athlete_id,
        actor_id=uuid4(),
        as_of=as_of,
    )

    assert result.athlete_id == athlete_id
    assert result.as_of == as_of
    assert {metric.code for metric in result.metrics} == {
        "wellness_index",
        "srpe_load",
        "external_load_distance",
        "sprint_distance",
    }
    assert all(metric.current is None for metric in result.metrics)
    assert all(metric.baseline_ready is False for metric in result.metrics)
    assert all(metric.z is None and metric.vs_normal is None for metric in result.metrics)


@pytest.mark.asyncio
async def test_page_reads_are_concurrency_bounded() -> None:
    client = ConcurrencyTrackingClient()
    as_of = date(2026, 8, 10)

    results = await read_metrics_many_fail_closed(
        client,
        requests=((uuid4(), as_of) for _ in range(12)),
        actor_id=uuid4(),
        max_concurrency=3,
    )

    assert len(results) == 12
    assert client.maximum == 3


@pytest.mark.asyncio
async def test_mismatched_upstream_identity_fails_closed() -> None:
    athlete_id = uuid4()
    as_of = date(2026, 8, 10)

    result = await read_metrics_fail_closed(
        MismatchedMetricsClient(),
        athlete_id=athlete_id,
        actor_id=uuid4(),
        as_of=as_of,
    )

    assert result.athlete_id == athlete_id
    assert result.as_of == as_of
    assert all(metric.current is None for metric in result.metrics)
