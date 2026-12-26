from dataclasses import dataclass


@dataclass(frozen=True)
class QueueStatus:
    name: str
    worker: str | None
    waiting: int
    running: int
    succeeded: int
    failed: int
    paused: bool
