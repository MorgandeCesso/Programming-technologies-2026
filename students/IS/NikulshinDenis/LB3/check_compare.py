from time import perf_counter

from logic.rag import ask_rag


questions = [
    "Сколько стоит аккумулятор АКБ-002?",
    "Как часто необходимо обслуживать ШО-03?",
    "Какая зарплата у сотрудников сервисной службы?",
    "Сколько стоит замена аккумулятора АКБ-004?"
]


for question in questions:
    print("\n" + "=" * 70)
    print(f"Вопрос: {question}")
    print("=" * 70)

    for mode in ["rag", "crag"]:
        start = perf_counter()

        result = ask_rag(question, mode=mode)

        elapsed = perf_counter() - start

        print(f"\nРежим: {mode.upper()}")
        print(f"Ответ: {result['answer']}")
        print(f"Источников: {len(result['sources'])}")
        print(f"Время ответа: {elapsed:.2f} сек.")

        if mode == "crag":
            for chunk in result["evaluated_chunks"]:
                print(
                    f"{chunk['filename']} | "
                    f"Чанк {chunk['chunk_index']} | "
                    f"{chunk['grade']}"
                )