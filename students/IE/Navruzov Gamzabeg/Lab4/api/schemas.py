from typing import Any, Literal
from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    message: str = Field(..., min_length=1, description="Вопрос пользователя агенту")
    mode: Literal["langgraph", "langchain"] | None = Field(
        default=None,
        description="Режим агента (langgraph — явный граф, langchain — create_agent)",
    )


class ToolTraceItem(BaseModel):
    tool: str
    args: dict[str, Any]
    result_preview: str


class AskResponse(BaseModel):
    answer: str
    mode: str
    tool_calls: list[ToolTraceItem]
    steps_count: int


class DocumentItem(BaseModel):
    doc_id: str
    template_code: str
    person_name: str
    department: str
    status: str
    analysis_mode_used: str
    ocr_confidence: float
    error_code: str | None
    processing_seconds: int
    folder_location: str
    notes: str


class IndexResponse(BaseModel):
    documents: int
    chunks: int
    skipped: int
