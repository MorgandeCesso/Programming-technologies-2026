import time

from app.db.knowledge_db import search


QUESTIONS = [
    "Какой минимальный тираж визиток BC-90?",

    "Какое разрешение должны иметь изображения "
    "для печати?",

    "За сколько времени изготовят листовки "
    "LF-A5 при срочном заказе?",

    "Сколько дней готовый заказ бесплатно "
    "хранится на складе?",

    "В течение какого срока можно подать "
    "претензию при обнаружении брака?",

    "Какой размер заработной платы "
    "у директора типографии?"
]


def main():

    for number, question in enumerate(
        QUESTIONS,
        start=1
    ):

        print("\n" + "=" * 70)

        print(f"Тест №{number}")
        print("Вопрос:", question)

        start = time.perf_counter()

        results = search(question)

        elapsed = time.perf_counter() - start

        print(
            f"Время поиска: {elapsed:.3f} сек."
        )

        for index, result in enumerate(
            results,
            start=1
        ):

            print("\n" + "-" * 50)

            print(f"Результат №{index}")
            print(f"Score: {result['score']:.4f}")
            print("Источник:", result["source"])
            print("Чанк:", result["chunk"])

            print("\nТекст фрагмента:")
            print(result["text"])


if __name__ == "__main__":
    main()