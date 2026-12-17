from openai import OpenAI

from app.config import API_KEY, BASE_URL, LLM_TIMEOUT


client = OpenAI(
    api_key=API_KEY,
    base_url=BASE_URL,
    timeout=LLM_TIMEOUT,
    max_retries=0
)