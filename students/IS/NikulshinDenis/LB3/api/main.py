import logging

from fastapi import FastAPI, HTTPException
from openai import (
    APIConnectionError,
    APITimeoutError,
    APIStatusError
)

from api.schemas import (
    QuestionRequest,
    AssistantResponse
)

from logic.rag import ask_rag


logger = logging.getLogger(__name__)


app = FastAPI(
    title="Equipment Service Assistant",
    description=(
        "Интеллектуальный помощник специалиста "
        "по техническому обслуживанию "
        "шахтного оборудования. "
        "Поддерживает методы RAG и CRAG. "
        "Использует учебную базу знаний."
    ),
    version="2.0.0"
)


@app.get("/health", tags=["System"])
def health():
    return {"status": "ok"}


@app.post(
    "/assistant/ask",
    response_model=AssistantResponse,
    tags=["Assistant"],
    summary="Запрос к интеллектуальному помощнику"
)
def ask_endpoint(request: QuestionRequest):
    try:
        return ask_rag(
            question=request.question,
            mode=request.mode
        )

    except APITimeoutError:
        logger.exception("LLM timeout")

        raise HTTPException(
            status_code=504,
            detail="Превышено время ожидания модели"
        )

    except APIConnectionError:
        logger.exception("LLM connection error")

        raise HTTPException(
            status_code=503,
            detail="Языковая модель недоступна"
        )

    except APIStatusError as exc:
        logger.exception("LLM API error")

        status_code = (
            503 if exc.status_code == 503 else 502
        )

        raise HTTPException(
            status_code=status_code,
            detail="Ошибка сервера языковой модели"
        )

    except ValueError:
        logger.exception("Invalid model response")

        raise HTTPException(
            status_code=502,
            detail="Некорректный ответ модели"
        )

    except Exception:
        logger.exception("Assistant error")

        raise HTTPException(
            status_code=500,
            detail="Внутренняя ошибка сервиса"
        )