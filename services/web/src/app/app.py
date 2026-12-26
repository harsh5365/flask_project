"""FastAPI application factory and dependency wiring."""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from prometheus_client import start_http_server
from sqlalchemy import Engine

from app.broker import app as celery_app
from app.database import create_database
from app.metrics import Metrics
from app.modules.access.admin_controller import router as admin_router
from app.modules.access.controller import router as access_router
from app.modules.access.keycloak import Keycloak
from app.modules.access.repositories.keycloak_directory_repository import (
    KeycloakDirectoryRepository,
)
from app.modules.access.repositories.sql_admin_repository import SQLAdminRepository
from app.modules.access.services.admin_service import AdminService
from app.modules.credits.controller import router as credits_router
from app.modules.credits.repositories.sql_credit_repository import SQLCreditRepository
from app.modules.credits.services.credit_service import CreditService
from app.modules.execution.settings import MODELS
from app.modules.execution.controller import router as execution_router
from app.modules.execution.repositories.http_provider import HTTPProvider
from app.modules.execution.repositories.sql_run_repository import SQLRunRepository
from app.modules.execution.services.run_service import RunService
from app.modules.prompts.controller import router as prompts_router
from app.modules.prompts.library_controller import router as library_router
from app.modules.prompts.repositories.elastic_index import ElasticIndex
from app.modules.prompts.repositories.ollama_runner import OllamaRunner
from app.modules.prompts.repositories.sql_prompt_repository import SQLPromptRepository
from app.modules.prompts.services.library_service import LibraryService
from app.modules.prompts.services.prompt_service import PromptService
from app.modules.queues.controller import router as queues_router
from app.modules.queues.repositories.celery_queue_repository import CeleryQueueRepository
from app.modules.queues.services.queue_service import QueueService


def execution_service(
    engine: Engine, library: LibraryService | None = None
) -> RunService:
    return RunService(
        SQLRunRepository(engine),
        library or LibraryService(SQLPromptRepository(engine), OllamaRunner()),
        HTTPProvider(),
        os.getenv("EXECUTION_ENCRYPTION_KEY"),
        {name: key for name in ("openai", "anthropic")
         if (key := os.getenv(f"PLATFORM_{name.upper()}_API_KEY"))},
    )


def create_app(test_config: dict | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""
    config = test_config or {}
    engine = create_database(config.get("DATABASE_URL"))

    port = os.getenv("METRICS_PORT")
    metrics = Metrics(engine) if port else None

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        server = None
        try:
            if metrics and port:
                server, _ = start_http_server(int(port), registry=metrics.registry)
            yield
        finally:
            if server:
                server.shutdown()
                server.server_close()
            engine.dispose()

    app = FastAPI(title="PromptHive", lifespan=lifespan)
    if metrics:
        app.state.metrics = metrics
        app.add_middleware(metrics.middleware)
    repository = SQLPromptRepository(engine)
    app.state.prompts = PromptService(repository, ElasticIndex())
    app.state.library = LibraryService(repository, OllamaRunner())
    app.state.execution = execution_service(engine, app.state.library)
    app.state.credits = CreditService(
        SQLCreditRepository(engine),
        {name: list(MODELS[name]) for name in ("openai", "anthropic")},
        list(app.state.execution.platform_keys),
    )
    app.include_router(credits_router)
    app.include_router(execution_router)
    app.state.admin = AdminService(
        SQLAdminRepository(engine), KeycloakDirectoryRepository()
    )
    app.include_router(admin_router)
    app.state.queues = QueueService(CeleryQueueRepository(celery_app))
    app.include_router(queues_router)
    app.include_router(library_router)
    app.include_router(prompts_router)
    app.state.keycloak = Keycloak()
    app.include_router(access_router)
    return app
