from dataclasses import dataclass
from uuid import UUID

from app.modules.prompts.message import Message


@dataclass(frozen=True)
class Prompt:
    id: UUID
    version: int
    title: str
    body: str
    public: bool
    messages: tuple[Message, ...]
    tags: tuple[str, ...]
    note: str | None
