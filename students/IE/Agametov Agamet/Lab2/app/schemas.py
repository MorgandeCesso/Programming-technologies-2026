from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.variant import EXAMPLE_MESSAGE

Category = Literal["quality", "packaging", "usability", "other"]
MatchStatus = Literal["matched", "not_found", "not_provided"]
NonEmptyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class CreateMessage(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    message: str = Field(examples=[EXAMPLE_MESSAGE])

    @field_validator("message")
    @classmethod
    def require_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Сообщение не может быть пустым.")
        return value


class Extraction(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    summary: NonEmptyText
    category: Category
    product_code: str | None
    rating_text: str | None
    usage_period: str | None
    details: str | None

    @field_validator("product_code", "rating_text", "usage_period", "details")
    @classmethod
    def empty_as_null(cls, value: str | None) -> str | None:
        return None if value is not None and not value.strip() else value


class Record(Extraction):
    id: int
    created_at: datetime
    message: str
    product_id: int | None
    match_status: MatchStatus


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorEnvelope(BaseModel):
    error: ErrorDetail
