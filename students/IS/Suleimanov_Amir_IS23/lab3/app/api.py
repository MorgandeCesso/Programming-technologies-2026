from typing import Annotated, Literal

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StringConstraints

from .database import IndexUnavailable
from .logic import Assistant
from .models import ModelFailure

Mode = Literal["classic", "crag"]
Grade = Literal["relevant", "partial", "irrelevant"]


class SearchRequest(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]
    limit: int = Field(3, ge=1, le=5)


class AskRequest(SearchRequest):
    mode: Mode = "classic"


class Source(BaseModel):
    source: str
    number: int
    text: str
    distance: float
    grade: Grade | None = None


class SearchResult(BaseModel):
    sources: list[Source]


class Verdict(BaseModel):
    source: str
    number: int
    grade: Grade


class Answer(SearchResult):
    mode: Mode
    answer: str
    grades: list[Verdict]


class IndexResult(BaseModel):
    documents: int
    chunks: int


def create_app(assistant: Assistant):
    api = FastAPI(title="Осмотр помещений — RAG", version="1.0")

    @api.exception_handler(IndexUnavailable)
    async def index_error(request: Request, exc: IndexUnavailable):
        return JSONResponse({"detail": str(exc)}, status_code=409)

    @api.exception_handler(ModelFailure)
    async def model_error(request: Request, exc: ModelFailure):
        return JSONResponse({"detail": str(exc)}, status_code=502)

    @api.post("/index", summary="Перестроить векторный индекс")
    def rebuild() -> IndexResult:
        return assistant.rebuild()

    @api.post("/search", response_model_exclude_none=True, summary="Найти ближайшие фрагменты")
    def search(body: SearchRequest) -> SearchResult:
        return {"sources": assistant.search(body.question, body.limit)}

    @api.post("/ask", response_model_exclude_none=True, summary="Ответить по документам")
    def ask(body: AskRequest) -> Answer:
        return assistant.ask(body.question, body.limit, body.mode)

    return api
