from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator

from datetime import datetime

class Schema(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    category: Literal[
        "new_print",
        "reprint",
        "design_and_print",
        "other"
    ]

    summary: str
    print_product_code: str | None
    quantity_text: str | None
    deadline_text: str | None
    details: str | None

    @field_validator("summary")
    @classmethod
    def validate_summary(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError(
                "Краткое содержание не может быть пустым"
            )

        return value

    @field_validator(
        "print_product_code",
        "quantity_text",
        "deadline_text",
        "details"
    )
    @classmethod
    def normalize_nullable(
        cls, value: str | None
    ) -> str | None:
        if value is None:
            return None

        return value.strip() or None

class OrderCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    message: str

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        if not value.strip():
            raise ValueError(
                "Сообщение не может быть пустым"
            )

        return value


class OrderResponse(Schema):
    model_config = ConfigDict(
        from_attributes=True,
        extra="forbid",
        strict=True
    )

    id: int
    created_at: datetime
    original_message: str
    product_id: int | None

    match_status: Literal[
        "matched",
        "not_found",
        "not_provided"
    ]