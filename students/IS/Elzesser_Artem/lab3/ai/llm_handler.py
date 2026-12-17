import json
from typing import TypeVar

from openai import AsyncOpenAI
from pydantic import BaseModel

from config import (
    BASE_URL,
    MODEL_NAME,
    MODEL_TOKEN,
    LLM_TIMEOUT,
)


T = TypeVar("T", bound=BaseModel)


async def generate(
    system_prompt: str,
    message: str,
    response_format: type[T],
) -> T:

    if not BASE_URL or not MODEL_NAME:
        raise RuntimeError("Проверьте настройки .env")

    schema = response_format.model_json_schema()
    instructions = (
        f"{system_prompt}\n\n"
        "Верни только один JSON-объект по заданной схеме, без Markdown.\n"
        f"JSON Schema:\n{json.dumps(schema, ensure_ascii=False)}"
    )

    async with AsyncOpenAI(
        base_url=BASE_URL,
        api_key=MODEL_TOKEN or "not-set",
        timeout=LLM_TIMEOUT,
    ) as client:
        response = await client.responses.parse(
            model=MODEL_NAME,
            instructions=instructions,
            input=message,
            temperature=0.0,
            store=False,
            text_format=response_format,
        )

    if response.status != "completed":
        raise ValueError("Генерация ответа не завершена")

    result = response.output_parsed
    if result is None:
        raise ValueError("Модель не вернула результат")

    return result
