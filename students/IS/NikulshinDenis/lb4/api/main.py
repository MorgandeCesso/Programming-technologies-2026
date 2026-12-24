import logging

import psycopg

from fastapi import FastAPI, HTTPException
from langgraph.errors import GraphRecursionError

from openai import (
    APIConnectionError,
    APITimeoutError,
    APIStatusError
)

from api.schemas import AgentRequest, AgentResponse
from logic.agent import ask_agent


logger = logging.getLogger(__name__)


app = FastAPI(
    title="Battery Monitoring Assistant",
    description=(
        "Интеллектуальный агент анализа состояния "
        "аккумуляторных батарей шахтного оборудования. "
        "Разработан средствами LangChain. "
        "Использует учебные данные."
    ),
    version="1.0.0"
)


@app.get("/health", tags=["System"])
def health():
    return {"status": "ok"}


@app.post(
    "/agent",
    response_model=AgentResponse,
    tags=["Agent"],
    summary="Запрос к интеллектуальному агенту"
)
def agent_endpoint(request: AgentRequest):

    try:
        return ask_agent(request.question)

    except GraphRecursionError:
        logger.exception("Agent recursion limit")

        raise HTTPException(
            status_code=502,
            detail="Превышено количество шагов агента"
        )

    except ValueError:
        logger.exception("Invalid model response")

        raise HTTPException(
            status_code=502,
            detail="Некорректный ответ модели"
        )

    except psycopg.OperationalError:
        logger.exception("Database unavailable")

        raise HTTPException(
            status_code=503,
            detail="База данных недоступна"
        )

    except Exception as exc:
        logger.exception("Agent error")

        cause = exc

        while cause is not None:

            if isinstance(cause, APITimeoutError):
                raise HTTPException(
                    status_code=504,
                    detail="Превышено время ожидания модели"
                )

            if isinstance(cause, APIConnectionError):
                raise HTTPException(
                    status_code=503,
                    detail="Языковая модель недоступна"
                )

            if isinstance(cause, APIStatusError):
                raise HTTPException(
                    status_code=(
                        503 if cause.status_code == 503
                        else 502
                    ),
                    detail="Ошибка сервера языковой модели"
                )

            cause = cause.__cause__

        raise HTTPException(
            status_code=500,
            detail="Внутренняя ошибка сервиса"
        )