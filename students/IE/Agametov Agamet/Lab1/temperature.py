from openai import OpenAI, OpenAIError, DefaultHttpxClient
from dotenv import load_dotenv
import os
import time

load_dotenv()

api_key = os.getenv("LMSTUDIO_API_KEY")
base_url = os.getenv("BASE_URL", "http://localhost:1234/v1")

client = OpenAI(api_key=api_key, base_url=base_url, http_client=DefaultHttpxClient(trust_env=False))

MODEL = "qwen3.5-2b"
MAX_TOKENS = 2048
RESULTS_FILE = "results_temperature_text.md"

prompt = (
    "Студент находит в библиотеке записку, написанную его почерком и датированную завтрашним днём. "
    "Придумай короткую историю с неожиданной концовкой. "
    "Напиши ровно три предложения одним абзацем без заголовка."
)

with open(RESULTS_FILE, "w", encoding="utf-8") as file:
    file.write(f"# {MODEL}, короткий рассказ, max_output_tokens {MAX_TOKENS}\n\n")
    file.write(f"**Задание:** {prompt}\n\n")

    for temperature in (0.2, 1.0):
        for attempt in (1, 2, 3):
            start = time.perf_counter()
            try:
                response = client.responses.create(
                    model=MODEL,
                    input=prompt,
                    temperature=temperature,
                    max_output_tokens=MAX_TOKENS,
                )
            except OpenAIError as e:
                print("Ошибка:", e)
                continue
            seconds = time.perf_counter() - start
            answer = response.output_text

            line = f"temperature {temperature} | попытка {attempt} | {seconds:.1f} с"
            print(line)
            print(answer, "\n")
            file.write(f"## {line}\n\n{answer}\n\n")

print(f"Ответы сохранены в {RESULTS_FILE}")
