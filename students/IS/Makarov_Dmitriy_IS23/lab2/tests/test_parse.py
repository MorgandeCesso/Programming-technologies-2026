import os
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from app.api.schemas import Schema
from app.logic.prompts import SYSTEM_PROMPT
from app.config import DATA_DIR


load_dotenv()

client = OpenAI(
    base_url=os.getenv("LM_STUDIO_BASE_URL"),
    api_key=os.getenv("LM_STUDIO_API_KEY"),
    timeout=float(
        os.getenv("LM_STUDIO_TIMEOUT", "120")
    ),
    max_retries=0
)

MODEL = os.getenv("LM_STUDIO_MODEL")

message = (
    "Нужно напечатать 200 листовок LF-A5 "
    "по новому готовому макету к пятнице. "
    "Печать с двух сторон."
)

print("Модель:", MODEL)
print("Исходное сообщение:", message)
print("\nОтправка запроса к LM Studio...")

start = time.perf_counter()

response = client.responses.parse(
    model=MODEL,
    input=[
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },
        {
            "role": "user",
            "content": message + "\n/no_think"
        }
    ],
    text_format=Schema,
    temperature=0.2,
    max_output_tokens=1024
)

elapsed = time.perf_counter() - start

result = response.output_parsed

if result is None:
    raise ValueError(
        "Модель не вернула структурированный результат"
    )

print("\nРезультат парсинга:")
print(result)

json_result = result.model_dump_json(indent=2)

print("\nРезультат в формате JSON:")
print(json_result)

data_dir = DATA_DIR

file_path = data_dir / "test_result.json"

file_path.write_text(
    json_result,
    encoding="utf-8"
)

print(f"\nВремя выполнения: {elapsed:.2f} сек.")
print("Тип результата:", type(result).__name__)
print("JSON сохранён в:", file_path.resolve())