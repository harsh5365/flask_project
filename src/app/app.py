"""FastAPI application factory and dependency wiring."""

from fastapi import FastAPI

from app.modules.tasks import task_blueprint
from app.modules.tasks.memory_repository import MemoryTaskRepository
from app.modules.tasks.service import TaskService


def create_app(test_config: dict | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(title="AI Demo Task API")
    config = test_config or {}

    repository = config.get("TASK_REPOSITORY") or MemoryTaskRepository()
    app.state.task_service = TaskService(repository)
    app.include_router(task_blueprint)
    return app
