from fastapi import FastAPI, HTTPException
from openai import APIError
from pydantic import BaseModel, ConfigDict, Field

from ai.agent import ask_agent

app = FastAPI(title="ЛР № 4. Агент для модератора ГИС Норильска")


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    message: str = Field(min_length=1, max_length=1000)


@app.post("/ask", summary="Задать вопрос от имени модератора")
def ask(question: Question):
    try:
        return ask_agent(question.message)
    except APIError as exc:
        raise HTTPException(503, "Проверьте запуск модели и настройки подключения.") from exc
    except RecursionError as exc:
        raise HTTPException(502, "Агент превысил лимит шагов.") from exc
