from typing import Protocol
from uuid import UUID

from app.modules.prompts.entities import Prompt


class PromptRepository(Protocol):
    def save(
        self, actor: str, key: UUID | None, title: str, body: str, public: bool
    ) -> Prompt | None: ...

    def visible(self, actor: str, keys: list[UUID]) -> dict[UUID, Prompt]: ...
