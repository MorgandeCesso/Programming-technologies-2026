import argparse
import json
from pathlib import Path

import httpx

from app.config import Settings
from app.variant import EXAMPLE_MESSAGE, RESOURCE

CASES = (
    (
        "Полное сообщение с известным кодом в нижнем регистре",
        EXAMPLE_MESSAGE,
        {"category": "usability", "product_code": "kt-204", "rating_text": "3 из 5",
         "usage_period": "три недели", "match_status": "matched"},
        ("скольз",),
    ),
    (
        "Отзыв без артикула и оценки",
        "Блендером пользуюсь два месяца. Ножи уже затупились.",
        {"category": "quality", "product_code": None, "rating_text": None,
         "usage_period": "два месяца", "details": None, "match_status": "not_provided"},
        ("затуп",),
    ),
    (
        "Неизвестный артикул",
        "Наушники, артикул ZZ-918, использовал месяц. Левый динамик перестал работать. Оценка 2 из 5.",
        {"category": "quality", "product_code": "ZZ-918", "rating_text": "2 из 5",
         "usage_period": "месяц", "match_status": "not_found"},
        ("лев", "динамик"),
    ),
    (
        "Отзыв об упаковке с известным артикулом",
        "У термокружки MT-350 коробка была помята и порвана. Ставлю 2 звезды.",
        {"category": "packaging", "product_code": "MT-350", "rating_text": "2 звезды",
         "usage_period": None, "match_status": "matched"},
        ("короб",),
    ),
    (
        "Сообщение о скидке",
        "Когда снова будет скидка на этот товар?",
        {"category": "other", "product_code": None, "rating_text": None,
         "usage_period": None, "details": None, "match_status": "not_provided"},
        ("скидк",),
    ),
)


def main() -> int:
    defaults = Settings.from_env()
    parser = argparse.ArgumentParser(description="Проверка API отзывов с реальной моделью")
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    results = []

    with httpx.Client(base_url=args.url, timeout=defaults.llm_timeout_seconds + 10, trust_env=False) as client:
        for scenario, message, expected, summary_fragments in CASES:
            response = client.post(RESOURCE, json={"message": message})
            record = response.json()
            differences = []
            if response.status_code != 201:
                differences.append(f"Ожидался HTTP 201, получен {response.status_code}")
            else:
                for field, value in expected.items():
                    actual = record[field]
                    if field in {"rating_text", "usage_period"} and isinstance(actual, str):
                        actual = actual.strip().casefold()
                    if actual != value:
                        differences.append(f"{field}: ожидалось {value!r}, получено {actual!r}")
                summary = record["summary"].casefold()
                for fragment in summary_fragments:
                    if fragment not in summary:
                        differences.append(f"В summary отсутствует фрагмент {fragment!r}")
                if record["message"] != message:
                    differences.append("Исходный текст изменился")
                if (record["product_id"] is not None) != (expected["match_status"] == "matched"):
                    differences.append("Неверно установлена связь со справочником")
                read_response = client.get(f"{RESOURCE}/{record['id']}")
                if read_response.status_code != 200 or read_response.json() != record:
                    differences.append("GET по ID не вернул сохранённую запись")
            results.append({
                "scenario": scenario,
                "request": {"message": message},
                "status": response.status_code,
                "elapsed_seconds": round(response.elapsed.total_seconds(), 2),
                "response": record,
                "differences": differences,
            })
            print(f"HTTP {response.status_code} | {scenario} | {', '.join(differences) or 'OK'}", flush=True)

        saved = client.get(RESOURCE)
        if saved.status_code != 200:
            raise SystemExit(f"GET {RESOURCE} вернул HTTP {saved.status_code}")
        saved_ids = {record["id"] for record in saved.json()}
        for result in results:
            if result["status"] == 201 and result["response"]["id"] not in saved_ids:
                result["differences"].append("Запись отсутствует в списке")

    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return int(any(result["differences"] for result in results))


if __name__ == "__main__":
    raise SystemExit(main())
