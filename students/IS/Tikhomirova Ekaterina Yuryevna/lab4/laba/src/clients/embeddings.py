import math
import httpx
from openai import OpenAI
from src.config import LM_BASE_URL, LM_API_KEY, EMBEDDING_MODEL, LLM_TIMEOUT

def embed_text(text: str) -> list[float]:
    text = text.strip()
    if not text:
        raise ValueError("текст не должен быть пустым")
    with httpx.Client(timeout=LLM_TIMEOUT, trust_env=False) as http_client:
        with OpenAI(base_url=LM_BASE_URL, api_key=LM_API_KEY, timeout=LLM_TIMEOUT, max_retries=0, http_client=http_client) as client:
            response = client.embeddings.create(model=EMBEDDING_MODEL, input=text)
    vector = response.data[0].embedding
    if not vector:
        raise ValueError("получен пустой вектор")
    norm = math.sqrt(sum(value * value for value in vector))
    if not math.isfinite(norm) or norm == 0:
        raise ValueError("некорректный вектор")
    return [value / norm for value in vector]
