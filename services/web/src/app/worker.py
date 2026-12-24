"""Celery entry point and periodic PostgreSQL outbox relay."""

import os
from uuid import UUID

from celery import Celery
from kombu import Exchange, Queue

from app.app import execution_service
from app.database import create_database
from app.modules.analytics import jobs as analytics
from app.modules.execution.repositories.sql_run_repository import SQLRunRepository
from app.modules.prompts import jobs
from app.modules.prompts.repositories.elastic_index import ElasticIndex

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
        "relay": {"task": "maintenance.relay", "schedule": 3.0},
        "runs": {"task": "maintenance.runs", "schedule": 3.0},
        "reports": {
            "task": "analytics.refresh",
            "schedule": float(os.getenv("REPORT_SECONDS", "30")),
        },
    },
)
engine = create_database()


@app.task(name="maintenance.relay")
def relay() -> None:
    for queue, key in jobs.pending(engine):
        app.send_task(f"{queue}.process", args=[key])


@app.task(name="maintenance.runs")
def relay_runs() -> None:
    retention = max(1, int(os.getenv("RUN_RETENTION_DAYS", "30")))
    for run_id in SQLRunRepository(engine).pending(retention):
        app.send_task("execution.process", args=[str(run_id)])


@app.task(name="indexing.process")
def index_prompt(key: str) -> None:
    jobs.process(engine, UUID(key), ElasticIndex())


@app.task(name="analytics.process")
def ingest_event(key: str) -> None:
    analytics.ingest(engine, UUID(key))


@app.task(name="analytics.refresh")
def refresh_reports() -> None:
    analytics.refresh(engine)


@app.task(name="execution.process")
def execute_run(key: str) -> None:
    execution_service(engine).process(UUID(key))
