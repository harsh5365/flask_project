from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True)
class Failure:
    id: UUID
    task: str
    occurred_at: datetime
    error: str
    retryable: bool
