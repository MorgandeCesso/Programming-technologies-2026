from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Category = Literal["borrow", "renew", "availability", "other"]


class MessageIn(BaseModel):
    message: str

    @field_validator("message")
    @classmethod
    def not_blank(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("пустое сообщение")
        return text


class Extraction(BaseModel):
    """Схема ответа модели."""

    model_config = ConfigDict(extra="forbid", strict=True)

    category: Category
    summary: str = Field(min_length=1)
    book_code: str | None
    reader_card: str | None
    requested_period: str | None
    details: str | None

    @field_validator(
        "book_code",
        "reader_card",
        "requested_period",
        "details",
        mode="before",
    )
    @classmethod
    def empty_to_none(cls, value):
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("ожидалась строка или null")
        text = value.strip()
        return text or None

    @field_validator("summary")
    @classmethod
    def summary_not_blank(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("пустое краткое содержание")
        return text


class LibraryRequestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    original_text: str
    category: str
    summary: str
    book_code: str | None
    reader_card: str | None
    requested_period: str | None
    details: str | None
    book_id: int | None
    match_status: str
