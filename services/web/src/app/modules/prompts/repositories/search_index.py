from typing import Protocol
from uuid import UUID

from app.modules.prompts.entities import Prompt


class SearchIndex(Protocol):
    def search(self, query: str, actor: str) -> list[tuple[UUID, int]]: ...

    def index(self, prompt: Prompt, owner: str) -> str: ...
