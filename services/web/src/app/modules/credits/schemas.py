from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Policy(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    signup: int = Field(ge=0, le=1_000_000_000)
    rate: int = Field(ge=0, le=1_000_000_000)
    cap: int = Field(ge=0, le=1_000_000_000)
    period: Literal["monthly", "lifetime"]
