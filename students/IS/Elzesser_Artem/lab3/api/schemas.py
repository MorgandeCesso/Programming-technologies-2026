from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


CategoryCode = Literal[
    "ROAD",
    "LIGHTING",
    "WASTE",
    "SNOW",
    "LANDSCAPING",
    "WATER",
]


class MessageIn(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    mode: Literal["rag", "crag"] = "rag"

    @field_validator("message")
    @classmethod
    def not_blank(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Пустое обращение")

        return value


class SourceOut(BaseModel):
    source: str
    chunk: int
    score: float
    verdict: str | None = None


class GeneratedResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category_code: CategoryCode | None
    description: str = Field(min_length=1)


class AnswerOut(BaseModel):
    mode: str
    category_code: CategoryCode | None
    category: str | None
    description: str
    status: str
    requires_moderation: bool = True
    reason: str | None = None

    retrieved: list[SourceOut] = Field(
        default_factory=list
    )

    sources: list[SourceOut] = Field(
        default_factory=list
    )