from typing import Protocol


class ModelDirectory(Protocol):
    def listing(self, provider: str) -> tuple[list[str], str]: ...
