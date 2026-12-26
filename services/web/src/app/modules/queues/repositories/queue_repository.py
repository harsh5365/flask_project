from typing import Protocol
from uuid import UUID

from app.modules.queues.snapshot import Snapshot


class QueueRepository(Protocol):
    def snapshot(self) -> Snapshot: ...

    def retry(self, key: UUID) -> bool: ...
