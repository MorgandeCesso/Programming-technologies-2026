from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class AgentRequest(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    question: str = Field(
        min_length=3,
        max_length=1000,
        description="Вопрос пользователя"
    )


class ToolResult(BaseModel):
    name: str
    result: Any


class AgentResponse(BaseModel):
    answer: str
    tools_used: list[str]
    tool_results: list[ToolResult]