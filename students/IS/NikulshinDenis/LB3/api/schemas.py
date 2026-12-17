from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class QuestionRequest(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    question: str = Field(
        min_length=3,
        max_length=1000,
        description="Вопрос пользователя"
    )

    mode: Literal["rag", "crag"] = Field(
        default="rag",
        description="Метод обработки запроса"
    )


class Source(BaseModel):
    filename: str
    chunk_index: int
    similarity: float
    grade: Literal[
        "relevant",
        "ambiguous",
        "irrelevant"
    ] | None = None


class EvaluatedChunk(Source):
    grade: Literal[
        "relevant",
        "ambiguous",
        "irrelevant"
    ]


class AssistantResponse(BaseModel):
    mode: Literal["rag", "crag"]
    answer: str
    sources: list[Source]
    evaluated_chunks: list[EvaluatedChunk]