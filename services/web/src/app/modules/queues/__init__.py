from functools import lru_cache

from app.broker import app
from app.modules.queues.repositories.celery_queue_repository import CeleryQueueRepository


@lru_cache
def _repository() -> CeleryQueueRepository:
    return CeleryQueueRepository(app)


def record_result(sender, task_id: str, args: tuple, state: str, retval: object, **kwargs) -> None:
    _repository().record(sender.name, task_id, args, state, retval)
