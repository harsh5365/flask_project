"""FastAPI application factory and dependency wiring."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import os

from fastapi import Depends, FastAPI

from app.modules.access.controller import require_user, router as access_router
from app.modules.access.keycloak import Keycloak
from app.modules.tasks import task_blueprint
from app.modules.tasks.configurations.database import create_database
from app.modules.tasks.repositories.sql_task_repository import SQLAlchemyTaskRepository
from app.modules.tasks.services.task_service import TaskService


def create_app(test_config: dict | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""
    config = test_config or {}

    repository = config.get("TASK_REPOSITORY")
    engine = None
    if repository is None:
        engine, sessions = create_database(
            config.get(
                "TASKS_DATABASE_URL",
                os.getenv("TASKS_DATABASE_URL", "sqlite:///./tasks.db"),
            )
        )
        repository = SQLAlchemyTaskRepository(sessions)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            if engine is not None:
                engine.dispose()
            else:
                close = getattr(repository, "close", None)
                if close is not None:
                    close()

    app = FastAPI(title="AI Demo Task API", lifespan=lifespan)
    app.state.task_service = TaskService(repository)
    app.state.keycloak = Keycloak()
    app.include_router(access_router)
    app.include_router(task_blueprint, dependencies=[Depends(require_user)])
    return app
