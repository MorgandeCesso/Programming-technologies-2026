import json
import time

from logic.agent import ask_agent


questions = [
    "Какое напряжение у АКБ-001?",

    "Как изменилась полная ёмкость АКБ-001 за весь период?",

    "Рассчитай SOH аккумулятора АКБ-001.",

    "Что означает признак data_valid согласно документации?",

    "Проверь отклонения у АКБ-003 и объясни "
    "критерий оценки согласно документации.",

    "Рассчитай текущий SOH аккумулятора АКБ-004."
]


for question in questions:
    print("\n" + "=" * 70)
    print("Вопрос:", question)

    start = time.perf_counter()

    try:
        result = ask_agent(question)

        print(json.dumps(
            result,
            ensure_ascii=False,
            indent=2
        ))

    except Exception as exc:
        print("Ошибка:", exc)

    print(
        f"Время: {time.perf_counter() - start:.2f} сек."
    )