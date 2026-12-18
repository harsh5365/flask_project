"""SQLAlchemy implementation of the task repository contract."""

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.modules.tasks.database_models import TaskRecord
from app.modules.tasks.entities import Task
from app.modules.tasks.repositories.task_repository import TaskRepository


class SQLAlchemyTaskRepository(TaskRepository):
    """Persist tasks through a SQLAlchemy session factory."""

    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self._sessions = sessions

    def list_all(self) -> list[Task]:
        with self._sessions() as session:
            records = session.scalars(select(TaskRecord).order_by(TaskRecord.id)).all()
            return [self._to_task(record) for record in records]

    def get(self, task_id: int) -> Task | None:
        with self._sessions() as session:
            record = session.get(TaskRecord, task_id)
            return self._to_task(record) if record else None

    def add(self, title: str) -> Task:
        with self._sessions() as session:
            record = TaskRecord(title=title)
            session.add(record)
            session.commit()
            session.refresh(record)
            return self._to_task(record)

    def delete(self, task_id: int) -> bool:
        with self._sessions() as session:
            record = session.get(TaskRecord, task_id)
            if record is None:
                return False
            session.delete(record)
            session.commit()
            return True

    @staticmethod
    def _to_task(record: TaskRecord) -> Task:
        return Task(id=record.id, title=record.title, completed=record.completed)
