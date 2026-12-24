from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ExtractedReview(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        str_min_length=1,
        strict=True,
    )

    category: Literal["quality", "packaging", "usability", "other"]
    summary: str
    product_code: str | None
    rating_text: str | None
    usage_period: str | None
    details: str | None


class ReviewResponse(ExtractedReview):
    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=False,
    )

    id: int
    created_at: datetime
    message: str
    product_id: int | None
    match_status: Literal["matched", "not_found", "not_provided"]


class ReviewCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(
        strict=True,
        pattern=r"\S",
        description="Текст одного отзыва. Должен содержать хотя бы один непробельный символ.",
        examples=["Пользуюсь чайником KT-204 неделю. Ручку удобно держать. Ставлю 5 из 5."],
    )


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    detail: ErrorDetail
