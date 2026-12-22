from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class Prompt:
    id: UUID
    version: int
    title: str
    body: str
    public: bool
