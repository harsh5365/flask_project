from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class Activity:
    occurred_at: datetime
    event_type: str
    actor: str | None
    category: str | None
