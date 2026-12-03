import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI, APIConnectionError, APIStatusError

load_dotenv(Path(__file__).with_name(".env"), override=True)

api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    raise SystemExit("В файле .env не найден OPENAI_API_KEY.")

client = OpenAI(
    api_key=api_key,
    base_url=os.getenv("OPENAI_BASE_URL", "https://openrouter.ai/api/v1"),
    timeout=60.0,
    max_retries=0,
)

print("Отправляем запрос. Ждём ответ…")

try:
    response = client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "openrouter/free"),
        messages=[
            {
                "role": "system",
                "content": os.getenv("SYSTEM_PROMPT", "Отвечай на русском."),
            },
            {
                "role": "user",
                "content": "Привет! Объясни в двух предложениях, что такое API.",
            },
        ],
        max_tokens=512,
    )
    print("Модель:", response.model)
    print("Ответ:", response.choices[0].message.content or "(Пустой ответ)")

except APIConnectionError:
    print("Не удалось подключиться: проверь интернет и доступ к OpenRouter.")

except APIStatusError as error:
    print("Ошибка API. HTTP-код:", error.status_code)
    print("401 — ключ; 402 — кредиты; 429 — лимит; 5xx — сбой сервиса.")
