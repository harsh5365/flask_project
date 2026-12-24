from contextlib import closing
from time import monotonic
from uuid import UUID

from cryptography.fernet import Fernet, InvalidToken

from app.modules.execution.entities import Run
from app.modules.execution.errors import ProviderError
from app.modules.execution.repositories.provider import Provider
from app.modules.execution.repositories.run_repository import RunRepository
from app.modules.execution.schemas import Submission
from app.modules.execution.settings import MODELS, Settings
from app.modules.prompts import LibraryService


class RunService:
    def __init__(
        self,
        runs: RunRepository,
        library: LibraryService,
        provider: Provider,
        encryption_key: str | None = None,
    ):
        self.runs = runs
        self.library = library
        self.provider = provider
        self.cipher = Fernet(encryption_key) if encryption_key else None

    def submit(self, actor: str, request: Submission) -> UUID | None:
        if sum(len(k) + len(v) for k, v in request.inputs.items()) > 24000 or any(
            "\0" in value for value in request.inputs.values()
        ):
            raise ValueError("Invalid variables")
        messages = self.library.render(
            actor, request.prompt_id, request.version, request.inputs
        )
        if not messages:
            return None
        provider = request.settings.provider
        if provider == "anthropic" and (
            any(m.role == "system" for m in messages[1:]) or messages[-1].role != "user"
        ):
            raise ValueError(
                "Claude requires a final user message and at most one leading system message"
            )
        if provider != "ollama" and not self.cipher:
            raise ValueError("Personal key execution is disabled")
        run = self.runs.enqueue(actor, request)
        if run is None:
            raise ValueError("Save a personal key in Run settings first.")
        return run

    def keys(self, actor: str) -> dict[str, str]:
        return self.runs.keys(actor)

    def change_key(self, actor: str, provider: str, secret: str | None) -> None:
        if provider not in MODELS or provider == "ollama":
            raise ValueError("Unsupported provider")
        if secret is None:
            self.runs.change_key(actor, provider, None, "")
            return
        if not self.cipher:
            raise ValueError("Personal key execution is disabled")
        if not 12 <= len(secret) <= 1024 or not all(
            33 <= ord(c) <= 126 for c in secret
        ):
            raise ValueError("Invalid provider key format")
        self.runs.change_key(
            actor, provider, self.cipher.encrypt(secret.encode()), secret[-4:]
        )

    def save_preferences(self, actor: str, prompt: UUID, settings: Settings) -> bool:
        if self.library.state(actor, prompt) is None:
            return False
        self.runs.save_preferences(actor, prompt, settings)
        return True

    def preferences(self, actor: str, prompt: UUID | None) -> Settings | None:
        if prompt is None:
            return Settings()
        if self.library.state(actor, prompt) is None:
            return None
        return self.runs.preferences(actor, prompt)

    def history(self, actor: str, prompt: UUID | None, offset: int) -> list[Run]:
        return self.runs.history(actor, prompt, offset)

    def get(self, actor: str, key: UUID) -> Run | None:
        return self.runs.get(actor, key)

    def cancel(self, actor: str, key: UUID) -> bool:
        return self.runs.cancel(actor, key)

    def delete(self, actor: str, key: UUID) -> bool:
        return self.runs.delete(actor, key)

    def process(self, key: UUID) -> None:
        claimed = self.runs.claim(key)
        if not claimed:
            return
        actor, run, credential = claimed
        try:
            messages = self.library.render(
                actor, run.prompt_id, run.version, run.inputs
            )
            if not messages:
                raise ProviderError("Prompt unavailable.")
            secret = ""
            if run.settings.provider != "ollama":
                if not self.cipher or not credential:
                    raise InvalidToken
                secret = self.cipher.decrypt(credential).decode()
            if not self.runs.save(run):
                return
            last = 0
            with closing(self.provider.stream(run, messages, secret)) as stream:
                for chunk in stream:
                    if not isinstance(chunk, str):
                        raise ProviderError("Invalid provider response.")
                    run.output += chunk.replace("\0", "")
                    if not chunk or monotonic() - last >= 0.2:
                        if not chunk and not self.runs.get(actor, key):
                            raise ProviderError("Prompt unavailable.")
                        if not self.runs.save(run):
                            return
                        last = monotonic()
            run.status = "completed"
        except InvalidToken:
            run.status, run.error = "failed", "Personal key unavailable."
        except ProviderError as error:
            run.status, run.error = "failed", str(error)
        if self.runs.save(run) and run.status == "completed":
            self.library.record_run(run.prompt_id)
