from openai import AsyncOpenAI

from ai.prompt import SYSTEM_PROMPT
from api.schemas import Extraction
from config import BASE_URL, LLM_TIMEOUT, MODEL, MODEL_TOKEN


client = AsyncOpenAI(
    base_url=BASE_URL,
    api_key=MODEL_TOKEN,
    timeout=LLM_TIMEOUT,
    max_retries=0,
)


async def llm_response(message: str) -> Extraction:

    result = await client.responses.parse(
        model=MODEL,
        instructions=SYSTEM_PROMPT,
        input=message,
        text_format=Extraction,
        timeout=LLM_TIMEOUT,
    )

    if result.status != "completed":
        raise ValueError("Генерация не завершена")

    if result.output_parsed is None:
        raise ValueError("Некорректный ответ модели")

    return result.output_parsed