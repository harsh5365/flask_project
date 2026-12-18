"""Task use cases and validation."""

from app.modules.tasks.model import Task
from app.modules.tasks.repository import TaskRepository


class TaskNotFoundError(LookupError):
    """Raised when a requested task does not exist."""


class TaskService:
    """Coordinates task use cases without depending on Flask or a database."""

    def __init__(self, repository: TaskRepository) -> None:
        self._repository = repository

    def list_tasks(self) -> list[Task]:
        return self._repository.list_all()

    def create_task(self, title: str) -> Task:
        normalized_title = title.strip()
        if not normalized_title:
            raise ValueError("Task title cannot be empty.")
        return self._repository.add(normalized_title)

    def delete_task(self, task_id: int) -> None:
        if not self._repository.delete(task_id):
            raise TaskNotFoundError(f"Task {task_id} was not found.")
