import json
import time

from pathlib import Path
from datetime import datetime
from statistics import mean

import httpx


API_URL = "http://127.0.0.1:8000/assistant/ask"

ROOT = Path(__file__).resolve().parent.parent

RESULTS_DIR = ROOT / "results"
RESULTS_DIR.mkdir(exist_ok=True)


QUESTIONS = [
    {
        "question": "Какой минимальный тираж визиток BC-90?",
        "expected": "100 штук"
    },
    {
        "question": "Какое минимальное разрешение должно быть у макета?",
        "expected": "300 DPI"
    },
    {
        "question": "За какое время можно срочно изготовить листовки LF-A5?",
        "expected": "6 часов при наличии производственной возможности"
    },
    {
        "question": "Сколько дней бесплатно хранится готовый заказ?",
        "expected": "14 календарных дней"
    },
    {
        "question": "В течение какого срока можно подать претензию по качеству?",
        "expected": "7 календарных дней"
    },
    {
        "question": "Какой размер заработной платы у директора типографии?",
        "expected": "Недостаточно информации"
    }
]


def run_test(client, question, expected, mode):

    print("\n" + "=" * 70)
    print("Режим:", mode.upper())
    print("Вопрос:", question)
    print("Ожидаемый ответ:", expected)

    start = time.perf_counter()

    try:
        response = client.post(
            API_URL,
            json={
                "message": question,
                "mode": mode
            }
        )

        elapsed = round(time.perf_counter() - start, 3)

        result = {
            "question": question,
            "expected_answer": expected,
            "mode": mode,
            "status_code": response.status_code,
            "elapsed_seconds": elapsed
        }

        if response.status_code != 200:

            print("Ошибка:", response.status_code)
            print(response.text)

            result["error"] = response.text

            return result

        data = response.json()

        sources = data.get("sources", [])

        included = sum(
            1 for source in sources
            if source.get("included_in_context")
        )

        excluded = len(sources) - included

        result.update({
            "answer": data.get("answer"),
            "tool_called": data.get("tool_called"),
            "server_elapsed_seconds": data.get(
                "elapsed_seconds"
            ),
            "retrieved_chunks": len(sources),
            "included_chunks": included,
            "excluded_chunks": excluded,
            "sources": sources
        })

        print("\nОтвет:")
        print(result["answer"])

        print("\nВремя:", elapsed, "сек.")
        print("Вызов инструмента:", result["tool_called"])
        print("Найдено чанков:", len(sources))
        print("Передано в контекст:", included)
        print("Исключено:", excluded)

        print("\nИсточники:")

        for source in sources:

            print(
                f"  {source['source']} | "
                f"score={source['score']} | "
                f"relevance={source.get('relevance')} | "
                f"included={source.get('included_in_context')}"
            )

        return result

    except Exception as error:

        print("Ошибка:", error)

        return {
            "question": question,
            "expected_answer": expected,
            "mode": mode,
            "status_code": None,
            "elapsed_seconds": round(
                time.perf_counter() - start, 3
            ),
            "error": str(error)
        }


def calculate_statistics(results, mode):

    mode_results = [
        result for result in results
        if result["mode"] == mode
    ]

    successful = [
        result for result in mode_results
        if result.get("status_code") == 200
        and "answer" in result
    ]

    return {
        "total_tests": len(mode_results),

        "successful_requests": len(successful),

        "failed_requests": (
            len(mode_results) - len(successful)
        ),

        "average_time": round(
            mean(
                result["elapsed_seconds"]
                for result in successful
            ),
            3
        ) if successful else None,

        "retrieved_chunks": sum(
            result["retrieved_chunks"]
            for result in successful
        ),

        "included_chunks": sum(
            result["included_chunks"]
            for result in successful
        ),

        "excluded_chunks": sum(
            result["excluded_chunks"]
            for result in successful
        )
    }


def main():

    results = []

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    output_file = (
        RESULTS_DIR / f"comparison_{timestamp}.json"
    )

    with httpx.Client(timeout=900.0) as client:

        for index, item in enumerate(QUESTIONS, start=1):

            print(f"\nТЕСТ {index} ИЗ {len(QUESTIONS)}")

            for mode in ("rag", "crag"):

                result = run_test(
                    client=client,
                    question=item["question"],
                    expected=item["expected"],
                    mode=mode
                )

                results.append(result)

                output_file.write_text(
                    json.dumps(
                        {"results": results},
                        ensure_ascii=False,
                        indent=4
                    ),
                    encoding="utf-8"
                )

    statistics = {
        "rag": calculate_statistics(results, "rag"),
        "crag": calculate_statistics(results, "crag")
    }

    report = {
        "model": "qwen/qwen3-8b",
        "embedding_model": "BAAI/bge-m3",
        "vector_database": "Qdrant",
        "statistics": statistics,
        "results": results
    }

    output_file.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=4
        ),
        encoding="utf-8"
    )

    print("\n" + "=" * 70)
    print("ИТОГОВОЕ СРАВНЕНИЕ")
    print("=" * 70)

    for mode, stats in statistics.items():

        print("\nРежим:", mode.upper())

        print("Всего тестов:", stats["total_tests"])

        print(
            "Успешных запросов:",
            stats["successful_requests"]
        )

        print(
            "Ошибок:",
            stats["failed_requests"]
        )

        print(
            "Среднее время:",
            stats["average_time"],
            "сек."
        )

        print(
            "Найдено чанков:",
            stats["retrieved_chunks"]
        )

        print(
            "Передано в контекст:",
            stats["included_chunks"]
        )

        print(
            "Исключено чанков:",
            stats["excluded_chunks"]
        )

    print("\nРезультаты сохранены в:")
    print(output_file)


if __name__ == "__main__":
    main()