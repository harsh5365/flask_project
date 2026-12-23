from uuid import UUID

from app.modules.prompts.discovery import Ranking
from app.modules.prompts.errors import SearchUnavailable
from app.modules.prompts.discovery_results import DiscoveryResults
from app.modules.prompts.entities import Prompt
from app.modules.prompts.message import Message
from app.modules.prompts.repositories.prompt_repository import PromptRepository
from app.modules.prompts.repositories.search_index import SearchIndex


class PromptService:
    def __init__(self, repository: PromptRepository, index: SearchIndex):
        self.repository = repository
        self.index = index

    def save(
        self,
        actor: str,
        key: UUID | None,
        title: str,
        messages: tuple[Message, ...] | str,
        public: bool,
        tags: tuple[str, ...] = (),
        note: str | None = None,
    ) -> Prompt | None:
        if isinstance(messages, str):
            messages = (Message("user", messages),)
        return self.repository.save(actor, key, title, messages, public, tags, note)

    def owned(self, actor: str) -> list[Prompt]:
        return self.repository.owned(actor)

    def history(self, actor: str, key: UUID) -> list[Prompt]:
        return self.repository.history(actor, key)

    def restore(self, actor: str, key: UUID, version: int) -> Prompt | None:
        for item in self.history(actor, key):
            if item.version == version:
                return self.repository.save(
                    actor,
                    key,
                    item.title,
                    item.messages,
                    None,
                    item.tags,
                    f"Restored version {version}",
                )
        return None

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

    def identify(self, actor: str, handle: str | None) -> None:
        if handle:
            self.repository.identify(actor, handle)

    def discover(
        self, actor: str, query: str, rank: Ranking, category: str, creator: str,
        suggest: bool = False,
    ) -> DiscoveryResults:
        query = query.strip()
        hits = []
        degraded = False
        if query and not suggest:
            try:
                hits = self.index.search(query, actor)
            except SearchUnavailable:
                degraded = True
        items = self.repository.discover(actor, query, rank, category, creator, hits)
        creators, collections = [], []
        if query and rank == "relevance":
            term = query.casefold()
            creators = sorted({
                item.creator for item in items
                if item.creator and term in item.creator.casefold()
            })
            collections = [
                name for name in self.repository.collections(actor)
                if term in name.casefold()
            ]
        return DiscoveryResults(items, creators, collections, self.repository.categories(), degraded)
