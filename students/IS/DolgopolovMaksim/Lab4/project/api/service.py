import json
import logging

from openai import APIConnectionError, APIStatusError, APITimeoutError
from api.schemas import APIError, AnswerOut
from ai.agent import ask_to_agent

logger = logging.getLogger(__name__)

def error(status_code: int, code: str, detail: str) -> APIError:
    return APIError(status_code=status_code, code=code, message=detail)

async def answer_question(message: str) -> AnswerOut:
    try:
        answer = await ask_to_agent(message)
    except APITimeoutError:
        raise error(504, "model_timeout", "Превышено время ожидания модели")
    except (APIConnectionError, APIStatusError):
        raise error(503, "model_unavailable", "Сервер модели недоступен")
    except RuntimeError as exc:
        raise error(500, "config_error", str(exc))
    except (ValueError, json.JSONDecodeError):
        raise error(502, "invalid_tool_call", "Модель передала некорректные аргументы функции")

    if isinstance(answer, list):
        return AnswerOut(answer=answer)

    if not isinstance(answer, str):
        raise error(502, "empty_model_response", "Модель вернула пустой ответ")

    text = answer.strip()
    if not text:
        raise error(502, "empty_model_response", "Модель вернула пустой ответ")
    return AnswerOut(answer=text)