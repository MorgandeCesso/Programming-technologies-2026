
from datetime import datetime
from typing import Literal
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


class ObservationExtract(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    category: Literal[
        "lighting",
        "furniture",
        "finishing",
        "other"
    ]

    summary: str = Field(min_length=1)

    room_code: str | None = Field(max_length=30)
    observed_object: str | None
    condition_text: str | None
    details: str | None

    @field_validator("summary")
    @classmethod
    def validate_summary(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Summary cannot be empty")
        return value

    @field_validator(
        "room_code",
        "observed_object",
        "condition_text",
        "details"
    )
    @classmethod
    def normalize_optional(cls, value):
        if value is None:
            return None

        value = value.strip()
        return value if value else None


class ObservationCreate(BaseModel):
    message: str = Field(min_length=1)

    @field_validator("message")
    @classmethod
    def validate_message(cls, value):
        if not value.strip():
            raise ValueError("Message cannot be empty")
        return value

class Observation(ObservationExtract):
    id: int
    created_at: datetime
    original_text: str
    room_id: int | None
    match_status: Literal["matched", "not_found", "not_provided"]
