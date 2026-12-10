from fastapi import FastAPI, HTTPException
from langgraph.errors import GraphRecursionError
from openai import APIConnectionError, APIError, APITimeoutError
from pydantic import BaseModel

from agent import ask_agent, build_agent


app = FastAPI(title="Начисление за комнату в общежитии")
_agent = None


class MessageIn(BaseModel):
    message: str


def error(status_code, code, description):
    raise HTTPException(
        status_code=status_code,
        detail={"error": code, "description": description},
    )


def get_agent():
    global _agent
    if _agent is None:
        _agent = build_agent()
    return _agent


@app.post("/charges/ask")
def ask(body: MessageIn):
    message = body.message.strip()
    if message == "":
        error(400, "empty_message", "Сообщение пустое")
    try:
        return ask_agent(get_agent(), message)
    except GraphRecursionError:
        error(502, "step_limit", "Достигнут лимит шагов агента")
    except APITimeoutError:
        error(504, "model_timeout", "Модель не ответила за 120 секунд")
    except APIConnectionError:
        error(503, "model_unavailable", "Сервер модели недоступен")
    except APIError:
        error(502, "model_error", "Ошибка обращения к модели")
