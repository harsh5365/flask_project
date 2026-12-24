import re
from uuid import UUID

from app.modules.prompts.entities import Prompt
from app.modules.prompts.library_state import LibraryState
from app.modules.prompts.message import Message
from app.modules.prompts.repositories.prompt_repository import PromptRepository
from app.modules.prompts.repositories.runner import Runner

VARIABLE = re.compile(r"{{\s*([A-Za-z_][A-Za-z_0-9]*)\s*}}")


class LibraryService:
    def __init__(self, repository: PromptRepository, runner: Runner):
        self.repository = repository
        self.runner = runner

    def explore(
        self, featured: bool, query: str, actor: str | None
    ) -> list[Prompt]:
        return self.repository.explore(featured, query.strip(), actor)

    def saved(self, actor: str, collection: str) -> list[Prompt]:
        return self.repository.saved(actor, collection)

    def remember(self, actor: str, key: UUID, collection: str) -> bool:
        return self.repository.remember(actor, key, collection)

    def forget(self, actor: str, key: UUID, collection: str) -> None:
        self.repository.forget(actor, key, collection)

    def feature(self, key: UUID, enabled: bool) -> bool:
        return self.repository.feature(key, enabled)

    def fork(self, actor: str, key: UUID, version: int) -> Prompt | None:
        return self.repository.fork(actor, key, version)

    def render(
        self, actor: str, key: UUID, version: int, values: dict[str, str]
    ) -> tuple[Message, ...] | None:
        original = self.repository.revision(actor, key, version)
        if original is None:
            return None
        rendered = []
        remaining = 12000

        def replace(match: re.Match[str]) -> str:
            nonlocal remaining
            value = values.get(match[1])
            if value is None or len(value) > remaining:
                raise ValueError("Missing variable or oversized input")
            remaining -= len(value)
            return value

        for message in original.messages:
            content = VARIABLE.sub(replace, message.content)
            rendered.append(Message(message.role, content))
        if len("\n".join(m.content for m in rendered)) > 12000:
            raise ValueError("Oversized input")
        return tuple(rendered)

    def run(
        self, actor: str, key: UUID, version: int, values: dict[str, str]
    ) -> str | None:
        rendered = self.render(actor, key, version, values)
        if rendered is None:
            return None
        output = self.runner.run(rendered)
        # Generation can outlast the original sharing permission.
        current = self.repository.revision(actor, key, version)
        if current is None:
            return None
        if current.public:
            self.record_run(key)
        return output

    def record_run(self, key: UUID) -> None:
        self.repository.record_run(key)

    def collections(self, actor: str) -> list[str]:
        return self.repository.collections(actor)

    def state(self, actor: str, key: UUID) -> LibraryState | None:
        return self.repository.state(actor, key)

    def star(self, actor: str, key: UUID, enabled: bool) -> bool:
        return self.repository.star(actor, key, enabled)

    def report(self, actor: str, key: UUID, version: int, reason: str) -> bool:
        return self.repository.report(actor, key, version, reason.strip())
