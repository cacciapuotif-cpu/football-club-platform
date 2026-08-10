"""Bootstrap the recurring nightly recovery through RQ's scheduler registry."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from rq.exceptions import NoSuchJobError
from rq.job import Job

from app.config import Settings, get_settings
from jobs.queue import get_queue
from jobs.retention import run_retention
from jobs.scoring import enqueue_recent_recovery

NIGHTLY_JOB_PREFIX = "nextgoal-scoring-recovery"
RETENTION_JOB_PREFIX = "nextgoal-retention"


def _next_run(now: datetime, hour_utc: int) -> datetime:
    candidate = now.astimezone(UTC).replace(
        hour=hour_utc,
        minute=0,
        second=0,
        microsecond=0,
    )
    return candidate if candidate > now else candidate + timedelta(days=1)


def schedule_nightly_recovery(
    *,
    settings: Settings | None = None,
    queue: Any | None = None,
    now: datetime | None = None,
) -> Any:
    resolved_settings = settings or get_settings()
    resolved_queue = queue or get_queue(resolved_settings)
    run_at = _next_run(now or datetime.now(UTC), resolved_settings.scoring_nightly_hour_utc)
    job_id = f"{NIGHTLY_JOB_PREFIX}-{run_at.date().isoformat()}"
    try:
        return Job.fetch(job_id, connection=resolved_queue.connection)
    except NoSuchJobError:
        return resolved_queue.enqueue_at(
            run_at,
            "jobs.scheduler.run_nightly_recovery",
            resolved_settings.scoring_recovery_days,
            resolved_settings.pipeline_version,
            job_id=job_id,
        )


def schedule_nightly_retention(
    *,
    settings: Settings | None = None,
    queue: Any | None = None,
    now: datetime | None = None,
) -> Any:
    resolved_settings = settings or get_settings()
    resolved_queue = queue or get_queue(resolved_settings)
    run_at = _next_run(now or datetime.now(UTC), resolved_settings.retention_nightly_hour_utc)
    job_id = f"{RETENTION_JOB_PREFIX}-{run_at.date().isoformat()}"
    try:
        return Job.fetch(job_id, connection=resolved_queue.connection)
    except NoSuchJobError:
        return resolved_queue.enqueue_at(
            run_at,
            "jobs.scheduler.run_nightly_retention",
            resolved_settings.retention_days,
            resolved_settings.derived_score_retention_days,
            job_id=job_id,
        )


def run_nightly_recovery(window_days: int, pipeline_version: str) -> int:
    """Schedule tomorrow first, then recover recent dates for retry safety."""

    schedule_nightly_recovery()
    return enqueue_recent_recovery(window_days, pipeline_version)


def run_nightly_retention(
    retention_days: int,
    derived_score_retention_days: int,
) -> dict[str, int]:
    """Schedule tomorrow first, then enforce both independent policies."""

    schedule_nightly_retention()
    result = run_retention(retention_days, derived_score_retention_days)
    return {
        "responses_deleted": result.responses_deleted,
        "derived_scores_deleted": result.derived_scores_deleted,
    }


def main() -> None:
    schedule_nightly_recovery()
    schedule_nightly_retention()


if __name__ == "__main__":
    main()
