from openai import AsyncOpenAI

from api.schemas import Extraction
from ai.prompt import SYSTEM_PROMPT
from config import BASE_URL, LLM_TIMEOUT, MODEL, MODEL_TOKEN

client = AsyncOpenAI(
    base_url=BASE_URL,
    api_key=MODEL_TOKEN or "not-set",
    timeout=LLM_TIMEOUT,
)


async def llm_response(message: str) -> Extraction:
    response = await client.responses.parse(
        model=MODEL,
        instructions=SYSTEM_PROMPT,
        input=message,
        text_format=Extraction,
        timeout=LLM_TIMEOUT,
    )
    if response.output_parsed is None:
        raise ValueError("модель не вернула данные")

    return response.output_parsed
