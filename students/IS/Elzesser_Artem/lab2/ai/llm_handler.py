
from openai import AsyncOpenAI

from ai.prompt import SYSTEM_PROMPT
from config import BASE_URL, LLM_TIMEOUT, MODEL, MODEL_TOKEN


client = AsyncOpenAI(
    base_url=BASE_URL,
    api_key=MODEL_TOKEN,
    timeout=LLM_TIMEOUT,
    max_retries=0,
)


async def llm_response(message: str) -> str:

    result = await client.responses.create(
        model=MODEL,
        instructions=SYSTEM_PROMPT,
        input=message,
        timeout=LLM_TIMEOUT,
    )

    if getattr(result, "status", None) != "completed":
        return ""

    try:
        text = result.output_text
    except (AttributeError, TypeError, ValueError):
        return ""

    return text if isinstance(text, str) else ""
