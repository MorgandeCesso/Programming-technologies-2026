from fastapi import FastAPI, HTTPException

from openai import (
    APITimeoutError,
    APIConnectionError,
    OpenAIError
)

from app.api.schemas import AskRequest, AskResponse
from app.logic.rag import ask


app = FastAPI(
    title="RAG-ассистент типографии",
    description=(
        "Интеллектуальный ассистент типографии "
        "ПринтЛаб с поддержкой RAG и CRAG"
    ),
    version="1.0.0"
)


@app.post(
    "/assistant/ask",
    response_model=AskResponse
)
def ask_assistant(request: AskRequest):

    try:

        return ask(
            question=request.message,
            mode=request.mode
        )

    except APITimeoutError:

        raise HTTPException(
            status_code=504,
            detail="Превышено время ожидания модели"
        )

    except APIConnectionError:

        raise HTTPException(
            status_code=503,
            detail="Сервер LM Studio недоступен"
        )

    except OpenAIError:

        raise HTTPException(
            status_code=502,
            detail="Ошибка обращения к языковой модели"
        )

    except ValueError as error:

        print(
            "Ошибка обработки:",
            type(error).__name__,
            str(error)
        )

        raise HTTPException(
            status_code=502,
            detail="Некорректный ответ модели"
        )

    except RuntimeError:

        raise HTTPException(
            status_code=500,
            detail="Ошибка обработки базы знаний"
        )