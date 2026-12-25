from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.modules.execution.settings import Settings


@dataclass
class Run:
    id: UUID
    prompt_id: UUID
    version: int
    inputs: dict[str, str]
    settings: Settings
    status: str
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    output: str
    input_tokens: int | None
    output_tokens: int | None
    estimated_usd: float | None
    error: str | None
    duration_ms: int | None
    cancel_requested: bool = False
    reserved_credits: float | None = None
    charged_credits: float | None = None
    refunded_credits: float | None = None
