from openai import DefaultHttpxClient, OpenAI

from ai.prompt import SYSTEM_PROMPT
from api.schemas import ExtractedReview
from config import API_KEY, BASE_URL, MODEL_NAME, TEMPERATURE, TIMEOUT

if not BASE_URL or not MODEL_NAME or not API_KEY or TIMEOUT <= 0:
    raise ValueError("Проверь настройки LM Studio в .env")

client = OpenAI(
    base_url=BASE_URL,
    api_key=API_KEY,
    timeout=TIMEOUT,
    max_retries=0,
    http_client=DefaultHttpxClient(trust_env=False),
)


def llm_response(message: str) -> ExtractedReview | None:
    """SDK передаёт JSON Schema в LM Studio и проверяет ответ через Pydantic."""
    response = client.chat.completions.parse(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": message},
        ],
        response_format=ExtractedReview,
        temperature=TEMPERATURE,
        max_tokens=300,
    )
    if not response.choices:
        return None
    return response.choices[0].message.parsed
