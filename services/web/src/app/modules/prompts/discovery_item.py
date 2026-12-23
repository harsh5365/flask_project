from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class DiscoveryItem:
    id: UUID
    version: int
    title: str
    public: bool
    tags: list[str]
    creator: str | None
    category: str | None
    stars: int
    runs: int
    trending: int
