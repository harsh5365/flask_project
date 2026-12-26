from dataclasses import dataclass

from app.modules.queues.entities import QueueStatus
from app.modules.queues.failure import Failure


@dataclass(frozen=True)
class Snapshot:
    queues: list[QueueStatus]
    failures: list[Failure]
