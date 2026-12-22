from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.modules.prompts.message import Message

Tag = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)
]


class Draft(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]
    body: str | None = Field(default=None, min_length=1, max_length=12000)
    messages: tuple[Message, ...] | None = Field(
        default=None, min_length=1, max_length=50
    )
    tags: tuple[Tag, ...] = Field(default=(), max_length=20)
    note: str | None = Field(default=None, max_length=500)
    public: bool = False

    @model_validator(mode="after")
    def validate_template(self) -> Self:
        if (self.messages is None) == (self.body is None):
            raise ValueError("Provide either messages or body")
        if self.body is not None:
            self.messages = (Message("user", self.body),)
        if len("\n".join(m.content for m in self.messages)) > 12000:
            raise ValueError("Combined messages exceed 12000 characters")
        self.tags = tuple(dict.fromkeys(self.tags))
        return self
