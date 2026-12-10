from openai import (
    OpenAI,
    OpenAIError,
    APITimeoutError,
    APIConnectionError,
    APIStatusError
)

from app.config import (
    LM_STUDIO_API_KEY,
    LM_STUDIO_BASE_URL,
    MODEL,
    TIMEOUT
)

from app.api.schemas import Schema
from app.logic.prompts import SYSTEM_PROMPT


client = OpenAI(
    api_key=LM_STUDIO_API_KEY,
    base_url=LM_STUDIO_BASE_URL,
    timeout=TIMEOUT,
    max_retries=0
)


class ModelError(Exception):

    def __init__(
        self,
        code: str,
        message: str
    ):
        self.code = code
        self.message = message

        super().__init__(message)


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
                "Отсутствует полный "
                "структурированный ответ"
            )

        return Schema.model_validate(
            result.model_dump()
        )

    except APITimeoutError as error:

        raise ModelError(
            code="model_timeout",
            message="Превышено время ожидания модели"
        ) from error

    except APIConnectionError as error:

        raise ModelError(
            code="model_unavailable",
            message="Сервер модели недоступен"
        ) from error

    except APIStatusError as error:

        if (
            error.status_code >= 500
            or error.status_code == 429
        ):
            raise ModelError(
                code="model_unavailable",
                message=(
                    "Сервис модели временно недоступен"
                )
            ) from error

        raise ModelError(
            code="model_error",
            message="Ошибка обращения к модели"
        ) from error

    except (ValueError, TypeError, OpenAIError) as error:

        raise ModelError(
            code="invalid_model_response",
            message="Ответ модели не соответствует схеме"
        ) from error