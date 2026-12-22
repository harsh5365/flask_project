"""Repository contract for task persistence."""

from typing import Protocol

from app.modules.tasks.entities import Task


class TaskRepository(Protocol):
    """Operations the service needs from a task store."""

    def list_all(self) -> list[Task]: ...

    def get(self, task_id: int) -> Task | None: ...

    def add(self, title: str) -> Task: ...

    def delete(self, task_id: int) -> bool: ...
