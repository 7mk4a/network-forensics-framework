"""Celery application: runs pipeline tasks (tool workers, normalizers) through Redis."""

import os

from celery import Celery

REDIS_URL = os.environ.get("REDIS_URL", "redis://redis:6379/0")

app = Celery("nff", broker=REDIS_URL, backend=REDIS_URL)


@app.task
def ping(message: str) -> dict:
    """Smallest possible task, used to check that the queue works end to end."""
    return {"pong": message}
