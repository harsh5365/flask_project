from typing import Protocol

from app.modules.prompts.message import Message


class Runner(Protocol):
    def run(self, messages: tuple[Message, ...]) -> str: ...
