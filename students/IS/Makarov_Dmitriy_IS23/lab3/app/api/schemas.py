from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator
)


class Schema(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    relevance: Literal[
        "relevant",
        "uncertain",
        "irrelevant"
    ]

    reason: str


class AskRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    message: str = Field(max_length=1000)

    mode: Literal["rag", "crag"] = "rag"

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str):

        if not value.strip():
            raise ValueError(
                "Вопрос не может быть пустым"
            )

        return value.strip()


class Source(BaseModel):

    source: str
    chunk: int
    score: float

    relevance: Literal[
        "relevant",
        "uncertain",
        "irrelevant"
    ] | None = None

    reason: str | None = None

    included_in_context: bool = True


class AskResponse(BaseModel):

    answer: str

    mode: Literal["rag", "crag"]

    tool_called: bool

    sources: list[Source]

    elapsed_seconds: float