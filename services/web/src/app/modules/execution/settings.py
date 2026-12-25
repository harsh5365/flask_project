from datetime import UTC, datetime
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

# Standard input and output USD per million tokens, excluding discounts.
MODELS = {
    "ollama": {"qwen3:4b": (0, 0)},
    "openai": {"gpt-4.1-mini": (0.4, 1.6), "gpt-4.1": (2, 8)},
    "gemini": {"gemini-3.5-flash-lite": (0.30, 2.50), "gemini-3.8-flash": (1.50, 7.50)},
    "openrouter": {"openai/gpt-4.1-mini": (0.4, 1.6), "openai/gpt-4.1": (2, 8)},
    "qwen": {"qwen-plus": (0.4, 1.2), "qwen-flash": (0.05, 0.4)},
    "deepseek": {"deepseek-flash": (0.3, 1.2), "deepseek-v4-pro": (1.32, 3.96)},
    "zai": {"glm-4.7-flash": (0, 0), "glm-4.7": (0.6, 2.2)},
    "anthropic": {"claude-haiku-4-5": (1, 5), "claude-sonnet-4-5": (3, 15)},
}


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    provider: Literal[
        "ollama",
        "openai",
        "anthropic",
        "gemini",
        "openrouter",
        "qwen",
        "deepseek",
        "zai",
    ] = "ollama"
    funding: Literal["personal", "platform"] = "personal"
    model: str = "qwen3:4b"
    max_tokens: int = Field(default=512, ge=1, le=4096)
    temperature: float | None = Field(default=None, ge=0, le=1)

    @model_validator(mode="after")
    def supported(self) -> Self:
        if self.model not in MODELS[self.provider]:
            raise ValueError("Unsupported provider/model pair")
        if self.funding == "platform" and self.provider not in ("openai", "anthropic"):
            raise ValueError("Platform funding unavailable for this provider")
        return self

    def cost(
        self,
        inputs: int | None,
        outputs: int | None,
        started_at: datetime | None = None,
    ) -> float | None:
        if self.provider == "ollama":
            return 0
        if inputs is None or outputs is None:
            return None
        read, write = MODELS[self.provider][self.model]
        # Google lists a half-price introductory rate through December 2026.
        if self.model == "gemini-3.8-flash" and (
            started_at or datetime.now(UTC)
        ) < datetime(2027, 1, 1, tzinfo=UTC):
            read, write = read / 2, write / 2
        return (inputs * read + outputs * write) / 1_000_000
