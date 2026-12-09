from typing import Any

from pydantic import BaseModel, Field


class QuestionRequest(BaseModel):
    question: str = Field(
        min_length=3,
        max_length=1000,
        description="Вопрос пользователя"
    )


class Source(BaseModel):
    filename: str
    chunk_index: int
    similarity: float


class RAGResponse(BaseModel):
    answer: str
    sources: list[Source]


class SQLResponse(BaseModel):
    question: str
    sql: str | None
    rows: list[dict[str, Any]]
    answer: str