"""Flask application factory and dependency wiring."""

from flask import Flask

from app.modules.tasks import task_blueprint
from app.modules.tasks.memory_repository import MemoryTaskRepository
from app.modules.tasks.service import TaskService


def create_app(test_config: dict | None = None) -> Flask:
    """Create and configure a Flask application."""
    app = Flask(__name__)
    app.config.from_mapping(SECRET_KEY="development-only-change-me")
    if test_config:
        app.config.update(test_config)

    repository = app.config.get("TASK_REPOSITORY") or MemoryTaskRepository()
    app.extensions["task_service"] = TaskService(repository)
    app.register_blueprint(task_blueprint)
    return app
