from typing import Protocol
from uuid import UUID

from app.modules.prompts.entities import Prompt
from app.modules.prompts.message import Message


class PromptRepository(Protocol):
    def save(
        self,
        actor: str,
        key: UUID | None,
        title: str,
        messages: tuple[Message, ...],
        public: bool | None,
        tags: tuple[str, ...],
        note: str | None,
    ) -> Prompt | None: ...

    def visible(self, actor: str, keys: list[UUID]) -> dict[UUID, Prompt]: ...

    def owned(self, actor: str) -> list[Prompt]: ...

    def history(self, actor: str, key: UUID) -> list[Prompt]: ...
