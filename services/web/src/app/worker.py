"""Celery entry point and periodic PostgreSQL outbox relay."""

import os
from uuid import UUID

import httpx
from celery.signals import task_postrun

from app.broker import app
from app.modules.queues import record_result
from app.app import execution_service
from app.database import create_database
from app.modules.analytics import jobs as analytics
from app.modules.execution.repositories.http_model_directory import HTTPModelDirectory
from app.modules.execution.services.catalog import refresh_models
from app.modules.execution.repositories.sql_run_repository import SQLRunRepository
from app.modules.prompts import jobs
from app.modules.prompts.repositories.elastic_index import ElasticIndex

task_postrun.connect(record_result)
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


@app.task(name="maintenance.models")
def sync_models() -> None:
    with httpx.Client(timeout=6) as client:
        refresh_models(SQLRunRepository(engine), HTTPModelDirectory(client))
