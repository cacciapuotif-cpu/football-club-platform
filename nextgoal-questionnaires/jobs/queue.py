from typing import Any

from redis import Redis
from rq import Queue

from app.config import Settings


def get_queue(settings: Settings) -> Queue:
    connection = Redis.from_url(settings.redis_url)
    return Queue(name=settings.rq_queue_name, connection=connection)


def pipeline_probe(payload: dict[str, Any], pipeline_version: str) -> dict[str, Any]:
    """Minimal deterministic job used to verify worker wiring."""

    return {"payload": payload, "pipeline_version": pipeline_version}
