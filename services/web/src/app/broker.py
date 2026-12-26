"""Shared Celery configuration for workers and administration."""

import os

from celery import Celery
from celery.schedules import crontab
from kombu import Exchange, Queue

queues = ("indexing", "execution", "email", "analytics", "maintenance")
app = Celery(
    "prompt_manager", broker=os.getenv("CELERY_BROKER_URL", "redis://redis:6379/0")
)
app.conf.update(
    task_queues=[Queue(name, Exchange(name), routing_key=name) for name in queues],
    task_default_queue="maintenance",
    task_routes={f"{name}.*": {"queue": name} for name in queues},
    task_ignore_result=True,
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    beat_schedule={
        "models": {"task": "maintenance.models", "schedule": crontab(hour=2, minute=0)},
        "relay": {"task": "maintenance.relay", "schedule": 3.0},
        "runs": {"task": "maintenance.runs", "schedule": 3.0},
        "reports": {
            "task": "analytics.refresh",
            "schedule": float(os.getenv("REPORT_SECONDS", "30")),
        },
    },
)
