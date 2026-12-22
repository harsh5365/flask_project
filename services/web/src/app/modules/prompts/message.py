from dataclasses import dataclass
from typing import Annotated, Literal

from pydantic import Field


@dataclass(frozen=True)
class Message:
    role: Literal["system", "user", "assistant"]
    content: Annotated[str, Field(min_length=1, max_length=12000)]

    def __post_init__(self) -> None:
        if not self.content.strip():
            raise ValueError("Message content cannot be blank")
