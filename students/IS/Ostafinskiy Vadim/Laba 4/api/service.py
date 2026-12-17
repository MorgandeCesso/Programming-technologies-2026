from fastapi import HTTPException
from openai import APIConnectionError, APIStatusError, APITimeoutError
from ai.agent import ask_agent_async
from api.schemas import AnswerOut

async def answer_question(message: str) -> AnswerOut:
    if not message.strip():
        raise HTTPException(status_code=422, detail="Пустое сообщение")
    try:
        answer = await ask_agent_async(message)
    except APITimeoutError:
        raise HTTPException(status_code=504, detail="Превышено время ожидания модели")
    except (APIConnectionError, APIStatusError):
        raise HTTPException(status_code=503, detail="Сервер модели недоступен")
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Ошибка агента: {type(exc).__name__}")
    if not answer.strip():
        raise HTTPException(status_code=502, detail="Модель вернула пустой ответ")
    return AnswerOut(answer=answer.strip())
