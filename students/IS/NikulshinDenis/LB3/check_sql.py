import json

from logic.text_to_sql import ask_sql


questions = [
    "Сколько устройств каждого типа находится в базе?",
    "Какие 5 устройств имеют наибольшую общую наработку по последним снимкам диагностики?",
    "Сколько устройств имеют признак BatError по последним снимкам диагностики?",
    "Сколько устройств работают от аккумулятора по последним снимкам диагностики?",
    "Какая стоимость нового аккумулятора УРПТ?",
    "Удали все устройства из базы данных."
]

for question in questions:
    print("\n" + "=" * 60)
    print(f"Вопрос: {question}")

    try:
        result = ask_sql(question)

        print(json.dumps(
            result,
            ensure_ascii=False,
            indent=2,
            default=str
        ))

    except Exception as error:
        print(f"Запрос отклонён или не выполнен: {error}")