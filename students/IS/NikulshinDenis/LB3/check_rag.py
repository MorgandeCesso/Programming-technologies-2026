import json

from logic.rag import ask_rag


questions = [
    "Что означает ошибка BatError?",
    "Можно ли определить остаточный ресурс АКБ только по наработке устройства?",
    "Какая максимальная рабочая температура оборудования УРПТ?"
]

for question in questions:
    print("\n" + "=" * 60)
    print(f"Вопрос: {question}")

    result = ask_rag(question)

    print(json.dumps(
        result,
        ensure_ascii=False,
        indent=2
    ))