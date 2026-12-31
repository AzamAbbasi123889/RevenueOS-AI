from __future__ import annotations

from datetime import datetime, timezone
from celery.utils.log import get_task_logger
from .celery_app import celery_app

logger = get_task_logger(__name__)


@celery_app.task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_jitter=True, max_retries=4)
def health_heartbeat(self):
    """Worker liveness task. Business events should be enqueued with stable event IDs."""
    now = datetime.now(timezone.utc).isoformat()
    logger.info("RevenueOS worker heartbeat at %s", now)
    return {"status": "ok", "timestamp": now, "task_id": self.request.id}


@celery_app.task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_jitter=True, max_retries=4)
def accept_automation_event(self, event_id: str, workspace_id: str, workflow_key: str, payload: dict):
    """Queue boundary for integrations; API remains the authorization and idempotency authority."""
    if not event_id or not workspace_id or not workflow_key:
        raise ValueError("event_id, workspace_id and workflow_key are required")
    # The worker deliberately does not perform external writes. The API event endpoint
    # validates workspace authorization and records the authoritative state transition.
    return {"accepted": True, "event_id": event_id, "workspace_id": workspace_id,
            "workflow_key": workflow_key, "payload_keys": sorted(payload.keys())}
