import re

from config import CRAG_MODEL
from logic.llm import client


GRADING_PROMPT = """
Ты модуль оценки полезности фрагментов базы знаний.

Определи, может ли фрагмент помочь ответить
на вопрос пользователя.

Категории:

relevant — содержит прямой ответ на вопрос.

ambiguous — содержит часть ответа, правила,
формулы, условия или дополнительные сведения,
необходимые для получения полного ответа.

irrelevant — не содержит полезной информации.

Важные правила:

1. Фрагмент не обязан содержать полный ответ.
2. Ответ может формироваться из нескольких документов.
3. Сохраняй сведения, необходимые для вычислений.
4. Учитывай точные модели и артикулы.
5. Стоимость услуг не является зарплатой.
6. Если фрагмент потенциально полезен,
   выбирай ambiguous вместо irrelevant.
7. Не исключай фрагмент только потому,
   что в нем отсутствует конкретный артикул,
   если он содержит применимое общее правило.

Примеры:

Вопрос: Сколько стоит замена детали А-100?
Фрагмент: Деталь А-100 стоит 5000 рублей.
Ответ: ambiguous

Вопрос: Сколько стоит замена детали А-100?
Фрагмент: Работа по замене детали стоит 1000 рублей.
Ответ: ambiguous

Вопрос: Как часто обслуживать модель М-10?
Фрагмент: Модель М-10 | ТО, дней: 45.
Ответ: relevant

Вопрос: Как часто обслуживать модель М-10?
Фрагмент: Интервал обслуживания определяется каталогом.
Ответ: ambiguous

Вопрос: Как часто обслуживать модель М-10?
Фрагмент: Модель М-20 обслуживается каждые 60 дней.
Ответ: irrelevant

Вопрос: Какая зарплата сотрудников?
Фрагмент: Стоимость ремонта составляет 1200 рублей.
Ответ: irrelevant

Верни только одно слово:
relevant, ambiguous или irrelevant.
"""


def parse_grade(raw_text):
    lines = [
        line.strip().lower()
        for line in raw_text.splitlines()
        if line.strip()
    ]

    if not lines:
        raise ValueError("Empty grading response")

    last_line = lines[-1].strip("`* .")

    match = re.fullmatch(
        r"(?:(?:ответ|оценка|answer|grade)\s*:\s*)?"
        r"(relevant|ambiguous|irrelevant)",
        last_line
    )

    if match is None:
        raise ValueError(
            f"Invalid grading response: {raw_text!r}"
        )

    return match.group(1)


def grade_chunk(question, content):
    prompt = (
        f"Вопрос: {question}\n\n"
        f"Фрагмент:\n{content}\n\n"
        "Оценка:"
    )

    response = client.responses.create(
        model=CRAG_MODEL,
        instructions=GRADING_PROMPT,
        input=prompt,
        temperature=0,
        max_output_tokens=128
    )

    return parse_grade(response.output_text)


def grade_chunks(question, chunks):
    graded = []

    print(f"\n[CRAG] Model: {CRAG_MODEL}")

    for index, chunk in enumerate(chunks, start=1):
        grade = grade_chunk(
            question,
            chunk["content"]
        )

        print(f"[CRAG] Chunk {index}: {grade}")

        graded.append({
            **chunk,
            "grade": grade
        })

    return graded


def filter_chunks(chunks):
    return [
        chunk
        for chunk in chunks
        if chunk["grade"] in {
            "relevant",
            "ambiguous"
        }
    ]