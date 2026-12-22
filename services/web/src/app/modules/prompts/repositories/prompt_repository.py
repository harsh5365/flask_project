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

    def revision(self, actor: str, key: UUID, version: int) -> Prompt | None: ...

    def fork(self, actor: str, key: UUID, version: int) -> Prompt | None: ...

    def explore(self, featured: bool) -> list[Prompt]: ...

    def saved(self, actor: str, collection: str) -> list[Prompt]: ...

    def remember(self, actor: str, key: UUID, collection: str) -> bool: ...

    def forget(self, actor: str, key: UUID, collection: str) -> None: ...

    def feature(self, key: UUID, enabled: bool) -> bool: ...
