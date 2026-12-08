import httpx
from langchain_openai import ChatOpenAI
from src.config import LM_BASE_URL, LM_API_KEY, LLM_MODEL, LLM_TIMEOUT

def create_model() -> ChatOpenAI:
    return ChatOpenAI(model=LLM_MODEL, base_url=LM_BASE_URL, api_key=LM_API_KEY, use_responses_api=True, temperature=0, max_tokens=512, max_retries=0, http_client=httpx.Client(timeout=LLM_TIMEOUT, trust_env=False), http_async_client=httpx.AsyncClient(timeout=LLM_TIMEOUT, trust_env=False))
