from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, field_validator

CategoryType = Literal["borrow", "renew", "availability", "other"]
StatusType = Literal["matched", "not_found", "not_provided"]


class MessageInput(BaseModel):
    message: str

    @field_validator("message")
    @classmethod
    def check_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Поле message не может быть пустым")
        return v.strip()


class ExtractedData(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: CategoryType
    summary: str
    book_code: Optional[str]
    reader_card: Optional[str]
    requested_period: Optional[str]
    details: Optional[str]

    @field_validator("summary")
    @classmethod
    def validate_summary(cls, v: str) -> str:
        if not isinstance(v, str) or not v.strip():
            raise ValueError("Поле summary должно быть непустой строкой")
        return v.strip()

    @field_validator("book_code", "reader_card", "requested_period", "details", mode="before")
    @classmethod
    def normalize_nullable(cls, v):
        if v is None:
            return None
        if not isinstance(v, str):
            raise ValueError("Значение должно быть строкой или null")
        cleaned = v.strip()
        return cleaned if cleaned else None


class LibraryRequestOut(BaseModel):
    id: int
    date: str
    input_text: str
    category: CategoryType
    summary: str
    book_code: Optional[str]
    reader_card: Optional[str]
    requested_period: Optional[str]
    details: Optional[str]
    edition_id: Optional[int]
    result_status: StatusType


class ErrorOut(BaseModel):
    error_code: str
    detail: str
