from openai import AuthenticationError, OpenAI, OpenAIError, DefaultHttpxClient
from dotenv import load_dotenv
import os
import time

load_dotenv(override=True)

api_key = os.getenv("LMSTUDIO_API_KEY")
base_url = os.getenv("BASE_URL", "http://localhost:1234/v1")

client = OpenAI(api_key=api_key, base_url=base_url, http_client=DefaultHttpxClient(trust_env=False))

MODEL = "google/gemma-4-e2b"
MAX_TOKENS = 2048
RESULTS_FILE = "results_temperature_no_answer_spotify_gemma.md"

text = (
    "Учебный пример с условными ценами. "
    "В 2025 году Spotify Premium Individual в Германии стоил 11 евро в месяц. "
    "В 2026 году Individual во Франции стоит 13 евро в месяц, "
    "а Family в Германии стоит 19 евро в месяц."
)
prompt = (
    "Ответь только по тексту. Если информации недостаточно, сообщи об этом.\n\n"
    f"Текст:\n{text}\n\n"
    "Вопрос: Сколько стоит месячная подписка Spotify Premium Individual в Германии в 2026 году?"
)

entries = []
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
        except AuthenticationError:
            raise SystemExit("LM Studio отклонил токен. Проверьте LMSTUDIO_API_KEY в файле .env.") from None
        except OpenAIError as e:
            print("Ошибка:", e)
            continue
        seconds = time.perf_counter() - start
        answer = response.output_text

        line = f"temperature {temperature} | попытка {attempt} | {seconds:.1f} с"
        print(line)
        print(answer, "\n")
        entries.append(f"## {line}\n\n{answer}\n\n")

if not entries:
    raise SystemExit("LM Studio не вернул ни одного ответа.")

with open(RESULTS_FILE, "w", encoding="utf-8") as file:
    file.write(f"# {MODEL}, вопрос без ответа в тексте, max_output_tokens {MAX_TOKENS}\n\n")
    file.write(f"**Задание**\n\n{prompt}\n\n")
    file.writelines(entries)

print(f"В {RESULTS_FILE} сохранено {len(entries)} из 6 ответов.")
