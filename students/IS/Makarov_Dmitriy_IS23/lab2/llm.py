from fastapi import HTTPException

from openai import (
    OpenAI,
    OpenAIError,
    APITimeoutError,
    APIConnectionError,
    APIStatusError
)

from config import (
    LM_STUDIO_API_KEY,
    LM_STUDIO_BASE_URL,
    MODEL,
    TIMEOUT
)

from schemas import Schema
from prompts import SYSTEM_PROMPT


client = OpenAI(
    api_key=LM_STUDIO_API_KEY,
    base_url=LM_STUDIO_BASE_URL,
    timeout=TIMEOUT,
    max_retries=0
)


def extract_order(message: str) -> Schema:

    try:
        response = client.responses.parse(
            model=MODEL,
            input=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                },
                {
                    "role": "user",
                    "content": message + "\n/no_think"
                }
            ],
            text_format=Schema,
            temperature=0.2,
            max_output_tokens=1024
        )

        result = response.output_parsed

        if (
            result is None
            or getattr(response, "status", None) == "incomplete"
        ):
            raise ValueError(
                "Отсутствует полный структурированный ответ"
            )

        return Schema.model_validate(
            result.model_dump()
        )

    except APITimeoutError:
        raise HTTPException(
            status_code=504,
            detail={
                "code": "model_timeout",
                "message": "Превышено время ожидания модели"
            }
        )

    except APIConnectionError:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "model_unavailable",
                "message": "Сервер модели недоступен"
            }
        )

    except APIStatusError as error:
        if error.status_code >= 500 or error.status_code == 429:
            raise HTTPException(
                status_code=503,
                detail={
                    "code": "model_unavailable",
                    "message": "Сервис модели временно недоступен"
                }
            )

        raise HTTPException(
            status_code=502,
            detail={
                "code": "model_error",
                "message": "Ошибка обращения к модели"
            }
        )

    except (ValueError, TypeError, OpenAIError):
        raise HTTPException(
            status_code=502,
            detail={
                "code": "invalid_model_response",
                "message": "Ответ модели не соответствует схеме"
            }
        )