from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.execution.settings import Settings


class Submission(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prompt_id: UUID
    version: int = Field(gt=0, le=2**63 - 1)
    inputs: dict[
        Annotated[str, Field(pattern=r"^[A-Za-z_]\w*$", max_length=12000)], str
    ] = Field(max_length=1000)
    settings: Settings = Settings()
