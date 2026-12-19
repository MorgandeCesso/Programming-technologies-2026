from openai import OpenAI, OpenAIError, DefaultHttpxClient
from dotenv import load_dotenv
import json
import os
import time

load_dotenv()

api_key = os.getenv("LMSTUDIO_API_KEY")
base_url = os.getenv("BASE_URL", "http://localhost:1234/v1")
models = os.getenv("MODELS", "qwen3.5-2b,google/gemma-4-e2b").split(",")

client = OpenAI(api_key=api_key, base_url=base_url, http_client=DefaultHttpxClient(trust_env=False))

TEMPERATURE = 0.2
MAX_TOKENS = 2048

prompts = [
    # 1. Объяснение понятия из программирования
    "Объясни простыми словами, что такое рекурсия в программировании. Приведи короткий пример на Python.",

    # 2. Небольшая функция на Python
    "Напиши функцию на Python is_palindrome(s), которая проверяет, является ли строка палиндромом. "
    "Регистр букв и пробелы не учитываются. Пример: is_palindrome('А роза упала на лапу Азора') -> True.",

    # 3. Поиск ошибки в готовом коде (цикл пропускает первый элемент: выходит 3.33 вместо 4.0)
    "Найди ошибку в этом коде на Python, объясни её и приведи исправленный вариант:\n\n"
    "def average(numbers):\n"
    "    total = 0\n"
    "    for i in range(1, len(numbers)):\n"
    "        total += numbers[i]\n"
    "    return total / len(numbers)\n\n"
    "print(average([2, 4, 6]))  # ожидается 4.0",

    # 4. Извлечение информации из текста с ответом в JSON
    "Извлеки из текста информацию о человеке и верни ТОЛЬКО JSON без пояснений и без markdown, с ключами: "
    "name, age, position, company, city, start_year, email. Значения age и start_year — числа.\n\n"
    "Текст: Иван Петров, 28 лет, с 2021 года работает backend-разработчиком в компании «Ромашка» в Казани. "
    "Для связи: ivan.petrov@example.com.",

    # 5. Вопрос, ответа на который в тексте нет
    "Ответь на вопрос, используя только приведённый текст. Если информации недостаточно, сообщи об этом.\n\n"
    "Текст: Компания «Северный ветер» разрабатывает систему мониторинга логов для промышленных предприятий. "
    "В команде 12 человек, офис находится в Новосибирске. Система собирает логи с оборудования "
    "и автоматически создаёт задачи для инженеров.\n\n"
    "Вопрос: Сколько стоит годовая подписка на систему мониторинга?",
]

with open("results_experiment.md", "w", encoding="utf-8") as file:
    file.write(f"# Пять запросов, temperature {TEMPERATURE}, max_output_tokens {MAX_TOKENS}\n\n")

    for model in models:
        for number, prompt in enumerate(prompts, 1):
            start = time.perf_counter()
            try:
                response = client.responses.create(
                    model=model,
                    input=prompt,
                    temperature=TEMPERATURE,
                    max_output_tokens=MAX_TOKENS,
                )
            except OpenAIError as e:
                print("Ошибка:", e)
                continue
            seconds = time.perf_counter() - start
            answer = response.output_text
            tokens = response.usage.output_tokens

            # Для запроса 4 проверяем формат: ответ должен целиком разбираться как JSON
            fmt = ""
            if number == 4:
                try:
                    fmt = " | JSON валиден" if isinstance(json.loads(answer), dict) else " | НЕ JSON"
                except ValueError:
                    fmt = " | НЕ JSON"

            line = f"{model} | запрос {number} | {seconds:.1f} с | {tokens} токенов | {tokens / seconds:.1f} ток/с{fmt}"
            print(line)
            file.write(f"## {line}\n\n{answer}\n\n")

print("\nОтветы сохранены в results_experiment.md")
