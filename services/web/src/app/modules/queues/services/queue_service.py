from uuid import UUID

from app.modules.queues.repositories.queue_repository import QueueRepository
from app.modules.queues.snapshot import Snapshot


class QueueService:
    def __init__(self, repository: QueueRepository):
        self.repository = repository

    def snapshot(self) -> Snapshot:
        return self.repository.snapshot()

    def retry(self, key: UUID) -> bool:
        return self.repository.retry(key)

    def set_paused(self, queue: str, paused: bool) -> bool:
        return self.repository.set_paused(queue, paused)
