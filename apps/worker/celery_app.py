from __future__ import annotations

import os
from celery import Celery

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
celery_app = Celery("revenueos", broker=REDIS_URL, backend=REDIS_URL, include=["apps.worker.tasks"])
celery_app.conf.update(
    task_serializer="json", result_serializer="json", accept_content=["json"],
    timezone="Asia/Kolkata", enable_utc=True, task_acks_late=True,
    worker_prefetch_multiplier=1, task_track_started=True,
    task_routes={"apps.worker.tasks.*": {"queue": "revenueos.events"}},
    beat_schedule={
        "revenueos-heartbeat-every-5-minutes": {
            "task": "apps.worker.tasks.health_heartbeat", "schedule": 300.0,
        },
    },
)
