from datetime import UTC, date, datetime
from unittest.mock import MagicMock, patch
from uuid import uuid4

from rq.exceptions import NoSuchJobError

from jobs.queue import get_queue, pipeline_probe
from jobs.scheduler import schedule_nightly_recovery, schedule_nightly_retention
from jobs.scoring import compute_derived_scores, enqueue_wearable_session_scoring


def test_get_queue_uses_configured_redis_and_queue(settings) -> None:
    redis_connection = MagicMock()
    queue = MagicMock()

    with (
        patch("jobs.queue.Redis.from_url", return_value=redis_connection) as from_url,
        patch("jobs.queue.Queue", return_value=queue) as queue_class,
    ):
        result = get_queue(settings)

    assert result is queue
    from_url.assert_called_once_with(settings.redis_url)
    queue_class.assert_called_once_with(
        name=settings.rq_queue_name,
        connection=redis_connection,
    )


def test_pipeline_probe_is_deterministic() -> None:
    assert pipeline_probe({"subject_id": "pseudo-1"}, "v2") == {
        "payload": {"subject_id": "pseudo-1"},
        "pipeline_version": "v2",
    }


def test_wearable_upload_hook_enqueues_exact_athlete_and_date() -> None:
    queue = MagicMock()
    queued_job = object()
    queue.enqueue.return_value = queued_job
    athlete_id = uuid4()
    session_date = date(2026, 8, 8)

    result = enqueue_wearable_session_scoring(
        queue,
        athlete_id,
        session_date,
        "pipeline-v3",
    )

    assert result is queued_job
    queue.enqueue.assert_called_once_with(
        compute_derived_scores,
        str(athlete_id),
        "2026-08-08",
        "pipeline-v3",
    )


def test_nightly_scheduler_registers_next_utc_run_idempotently(settings) -> None:
    queue = MagicMock()
    queue.connection = MagicMock()
    queued_job = object()
    queue.enqueue_at.return_value = queued_job
    now = datetime(2026, 8, 8, 3, 30, tzinfo=UTC)

    with patch(
        "jobs.scheduler.Job.fetch",
        side_effect=NoSuchJobError,
    ) as fetch:
        result = schedule_nightly_recovery(settings=settings, queue=queue, now=now)

    assert result is queued_job
    fetch.assert_called_once_with(
        "nextgoal-scoring-recovery-2026-08-09",
        connection=queue.connection,
    )
    call = queue.enqueue_at.call_args
    assert call.args[0] == datetime(2026, 8, 9, 2, 0, tzinfo=UTC)
    assert call.args[1] == "jobs.scheduler.run_nightly_recovery"
    assert call.args[2:] == (7, "test-v1")
    assert call.kwargs == {"job_id": "nextgoal-scoring-recovery-2026-08-09"}


def test_retention_scheduler_uses_independent_policy_and_hour(settings) -> None:
    queue = MagicMock()
    queue.connection = MagicMock()
    queued_job = object()
    queue.enqueue_at.return_value = queued_job
    now = datetime(2026, 8, 8, 3, 30, tzinfo=UTC)

    with patch("jobs.scheduler.Job.fetch", side_effect=NoSuchJobError) as fetch:
        result = schedule_nightly_retention(settings=settings, queue=queue, now=now)

    assert result is queued_job
    fetch.assert_called_once_with(
        "nextgoal-retention-2026-08-09",
        connection=queue.connection,
    )
    call = queue.enqueue_at.call_args
    assert call.args == (
        datetime(2026, 8, 9, 3, 0, tzinfo=UTC),
        "jobs.scheduler.run_nightly_retention",
        365,
        730,
    )
    assert call.kwargs == {"job_id": "nextgoal-retention-2026-08-09"}
