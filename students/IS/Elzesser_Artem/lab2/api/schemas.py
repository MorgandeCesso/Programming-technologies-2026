from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, StrictStr, field_validator

Category = Literal["new_print", "reprint", "design_and_print", "other"]
MatchStatus = Literal["matched", "not_found", "not_provided"]


class MessageIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: StrictStr

    @field_validator("message")
    @classmethod
    def not_blank(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("пустое сообщение")
        return text


class Extraction(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    category: Category
    summary: StrictStr
    print_product_code: StrictStr | None
    quantity_text: StrictStr | None
    deadline_text: StrictStr | None
    details: StrictStr | None

    @field_validator("print_product_code", "quantity_text", "deadline_text", "details", mode="before")
    @classmethod
    def empty_to_none(cls, value):
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("ожидалась строка или null")
        return value.strip() or None

    @field_validator("summary")
    @classmethod
    def summary_not_blank(cls, value: str) -> str:
        result = value.strip()
        if not result:
            raise ValueError("пустое краткое содержание")
        return result


class PrintOrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    source_text: str
    category: Category
    summary: str
    print_product_code: str | None
    quantity_text: str | None
    deadline_text: str | None
    details: str | None
    print_product_id: int | None
    match_status: MatchStatus
