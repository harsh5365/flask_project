from collections.abc import Generator
from typing import Protocol

from app.modules.execution.entities import Run
from app.modules.prompts import Message


class Provider(Protocol):
    def stream(
        self, run: Run, messages: tuple[Message, ...], secret: str
    ) -> Generator[str]: ...
