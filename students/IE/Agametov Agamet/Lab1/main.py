from openai import OpenAI, OpenAIError, DefaultHttpxClient
from dotenv import load_dotenv
import json
import os
import urllib.request

load_dotenv()

api_key = os.getenv("LMSTUDIO_API_KEY")
base_url = os.getenv("BASE_URL", "http://localhost:1234/v1")
models = os.getenv("MODELS", "qwen3.5-2b,google/gemma-4-e2b").split(",")

client = OpenAI(api_key=api_key, base_url=base_url, http_client=DefaultHttpxClient(trust_env=False))

print("Локальный ИИ-помощник для студентов - проверка сервера LM Studio\n")
print("Модели на сервере:")
for model in client.models.list().data:
    print(f"  - {model.id}")

url = base_url.replace("/v1", "/api/v0/models")
request = urllib.request.Request(url, headers={"Authorization": f"Bearer {api_key}"})
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # тоже без прокси
with opener.open(request) as r:
    info = {m["id"]: m for m in json.load(r)["data"]}

for model in models:
    m = info.get(model, {})
    print(f"\n=== {model} ===")
    print(f"Архитектура: {m.get('arch')}, квантование: {m.get('quantization')}, "
          f"контекст: {m.get('loaded_context_length')} (максимум {m.get('max_context_length')})")
    try:
        response = client.responses.create(model=model, input="Привет! Ответь одним предложением, кто ты.")
        print(response.output_text)
    except OpenAIError as e:
        print("Ошибка:", e)
