import asyncio
import json

from openai import (
    APIConnectionError,
    APIResponseValidationError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    ContentFilterFinishReasonError,
    LengthFinishReasonError,
)
 
from app.config import Settings
from app.schemas import Extraction
from app.variant import SYSTEM_PROMPT


class ModelError(Exception):
    def __init__(self, status_code: int, code: str, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.code = code


def invalid_response() -> ModelError:
    return ModelError(502, "invalid_model_response", "Ответ модели не соответствует схеме извлечения.")


def unique_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Повторяющийся ключ JSON: {key}")
        result[key] = value
    return result


async def extract(client: AsyncOpenAI, settings: Settings, message: str) -> Extraction:
    try:
        response = await asyncio.wait_for(
            client.chat.completions.parse(
                model=settings.llm_model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": message},
                ],
                response_format=Extraction,
                temperature=0,
                max_tokens=1024,
            ),
            timeout=settings.llm_timeout_seconds,
        )
        if not response.choices:
            raise invalid_response()
        choice = response.choices[0]
        content = choice.message.content
        extracted = choice.message.parsed
        if choice.finish_reason != "stop" or not isinstance(extracted, Extraction) or content is None:
            raise invalid_response()

        # The SDK parses the values. Inspect the original JSON for duplicate keys.
        json.loads(content, object_pairs_hook=unique_keys)
        return extracted
    except (APITimeoutError, TimeoutError) as error:
        raise ModelError(504, "model_timeout", "Истекло время ожидания ответа модели.") from error
    except APIConnectionError as error:
        raise ModelError(503, "model_unavailable", "Сервер локальной модели недоступен.") from error
    except (
        APIResponseValidationError,
        LengthFinishReasonError,
        ContentFilterFinishReasonError,
        ValueError,
        AttributeError,
        TypeError,
        RecursionError,
    ) as error:
        raise invalid_response() from error
    except APIStatusError as error:
        if error.status_code in {408, 504}:
            raise ModelError(504, "model_timeout", "Истекло время ожидания ответа модели.") from error
        if error.status_code in {429, 503}:
            raise ModelError(503, "model_unavailable", "Сервер локальной модели недоступен.") from error
        if error.status_code in {401, 403}:
            raise ModelError(502, "model_auth_failed", "Сервер модели отклонил API-ключ.") from error
        raise invalid_response() from error
