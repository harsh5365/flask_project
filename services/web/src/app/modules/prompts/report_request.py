from pydantic import BaseModel, Field


class ReportRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=1000, pattern=r"\S")
