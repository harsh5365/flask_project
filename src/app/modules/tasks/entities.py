"""Storage-independent task entity."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Task:
    id: int
    title: str
    completed: bool = False
