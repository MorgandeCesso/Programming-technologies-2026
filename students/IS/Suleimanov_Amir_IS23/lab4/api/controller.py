from typing import Annotated

from fastapi import APIRouter, HTTPException
from langgraph.errors import GraphRecursionError
from openai import APIConnectionError, APIStatusError, APITimeoutError
from pydantic import BaseModel, StringConstraints

from ai.agent import ask_agent_async

router = APIRouter()


class Question(BaseModel):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class Reply(BaseModel):
    answer: str
    tools: list[str]


@router.post("/ask", response_model=Reply)
async def ask(request: Question):
    try:
        return await ask_agent_async(request.message)
    except APITimeoutError as exc:
        raise HTTPException(504, "Истекло время ожидания модели") from exc
    except APIConnectionError as exc:
        raise HTTPException(503, "Сервер модели недоступен") from exc
    except (APIStatusError, GraphRecursionError, ValueError) as exc:
        raise HTTPException(502, "Не удалось получить итоговый ответ модели") from exc
