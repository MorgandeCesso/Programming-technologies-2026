import argparse
import json
import os
from datetime import datetime
from pathlib import Path
from time import perf_counter

from dotenv import load_dotenv
from openai import APIConnectionError, APIStatusError, OpenAI

LAB = Path(__file__).resolve().parent
MODELS = {
    "coder": "qwen2.5-coder-1.5b-instruct",
    "instruct": "qwen2.5-1.5b-instruct",
}
MAX_OUTPUT_TOKENS = 512


def read_prompts():
    # Заголовок нужен для отчёта. Модели отправляем только текст под ним.
    text = (LAB / "prompts.md").read_text(encoding="utf-8-sig")
    prompts = []
    for section in ("\n" + text).split("\n## ")[1:]:
        title, _, question = section.partition("\n")
        prompts.append((title.strip(), question.strip()))
    if len(prompts) != 5 or any(not question for _, question in prompts):
        raise SystemExit(
            "Проверь prompts.md: нужны пять разделов с заголовками ## и текстом."
        )
    return prompts


def run(client, model_id, temperature_test=False):
    prompts = read_prompts()
    if temperature_test:
        # Один запрос, три отдельных запуска для каждой температуры.
        cases = [(prompts[0], t, n) for t in (0.2, 1.0) for n in (1, 2, 3)]
        mode = "temperature"
    else:
        cases = [(prompt, 0.2, 1) for prompt in prompts]
        mode = "comparison"

    folder = LAB / "results"
    folder.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    path = folder / f"{model_id}_{mode}_{stamp}.json"
    results = []
    for (title, question), temperature, repeat in cases:
        print(
            f"\n{title} | температура {temperature} | запуск {repeat}",
            flush=True,
        )
        # Каждый запрос независим. Засекаем время до получения полного ответа.
        start = perf_counter()
        response = client.responses.create(
            model=model_id,
            input=question,
            temperature=temperature,
            max_output_tokens=MAX_OUTPUT_TOKENS,
        )
        seconds = round(perf_counter() - start, 3)
        answer = response.output_text
        results.append(
            {
                "task": title,
                "prompt": question,
                "requested_model": model_id,
                "response_model": response.model,
                "temperature": temperature,
                "max_output_tokens": MAX_OUTPUT_TOKENS,
                "repeat": repeat,
                "seconds": seconds,
                "status": response.status,
                "answer": answer,
            }
        )
        # Сохраняем после каждого ответа на случай остановки сервера в середине прогона.
        path.write_text(
            json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(
            f"Ответила модель: {response.model} | {seconds} с | {response.status}"
        )
        print(answer)
        print(f"Сохранено в {path.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Сравнение локальных моделей в LM Studio"
    )
    parser.add_argument(
        "--model",
        choices=MODELS,
        default="coder",
        help="Какую модель проверить",
    )
    parser.add_argument(
        "--temperature-test",
        action="store_true",
        help="Повторить первый запрос по три раза при 0.2 и 1.0",
    )
    args = parser.parse_args()

    load_dotenv(LAB / ".env")
    api_key = os.getenv("LM_STUDIO_API_KEY")
    if not api_key:
        raise SystemExit(
            "Добавь LM_STUDIO_API_KEY в файл .env рядом с main.py"
        )
    client = OpenAI(
        api_key=api_key,
        base_url="http://127.0.0.1:1234/v1",
        max_retries=0,
        timeout=300,
    )
    try:
        run(client, MODELS[args.model], args.temperature_test)
    except APIConnectionError:
        raise SystemExit(
            "Нет ответа от LM Studio. Проверь Status: Running, порт 1234 и журнал сервера."
        )
    except APIStatusError as error:
        raise SystemExit(
            f"LM Studio вернула HTTP {error.status_code}: {error.message}"
        )
