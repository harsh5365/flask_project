from uuid import UUID

from app.modules.prompts.entities import Prompt
from app.modules.prompts.repositories.prompt_repository import PromptRepository
from app.modules.prompts.repositories.search_index import SearchIndex


class PromptService:
    def __init__(self, repository: PromptRepository, index: SearchIndex):
        self.repository = repository
        self.index = index

    def save(
        self, actor: str, key: UUID | None, title: str, body: str, public: bool
    ) -> Prompt | None:
        return self.repository.save(actor, key, title, body, public)

    def get(self, actor: str, key: UUID) -> Prompt | None:
        return self.repository.visible(actor, [key]).get(key)

    def search(self, actor: str, query: str) -> list[Prompt]:
        hits = self.index.search(query, actor)
        current = self.repository.visible(actor, [key for key, _ in hits])
        return [
            current[key]
            for key, version in hits
            if key in current and current[key].version == version
        ]
