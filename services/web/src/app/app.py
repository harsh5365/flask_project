"""FastAPI application factory and dependency wiring."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

from app.modules.access.controller import require_user, router as access_router
from app.modules.access.keycloak import Keycloak
from app.modules.prompts.controller import router as prompts_router
from app.modules.prompts.repositories.elastic_index import ElasticIndex
from app.modules.prompts.repositories.sql_prompt_repository import SQLPromptRepository
from app.modules.prompts.services.prompt_service import PromptService
from app.modules.tasks import task_blueprint
from app.modules.tasks.configurations.database import create_database
from app.modules.tasks.repositories.sql_task_repository import SQLAlchemyTaskRepository
from app.modules.tasks.services.task_service import TaskService


def create_app(test_config: dict | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""
    config = test_config or {}

    repository = config.get("TASK_REPOSITORY")
    engine, sessions = create_database(config.get("TASKS_DATABASE_URL"))
    if repository is None:
        repository = SQLAlchemyTaskRepository(sessions)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            engine.dispose()
            if close := getattr(repository, "close", None):
                close()

    app = FastAPI(title="Prompt Manager", lifespan=lifespan)
    app.state.prompts = PromptService(SQLPromptRepository(engine), ElasticIndex())
    app.include_router(prompts_router)
    app.state.task_service = TaskService(repository)
    app.state.keycloak = Keycloak()
    app.include_router(access_router)
    app.include_router(task_blueprint, dependencies=[Depends(require_user)])
    return app
