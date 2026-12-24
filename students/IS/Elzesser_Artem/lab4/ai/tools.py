import json
from pathlib import Path

from langchain.tools import tool

DATA = Path(__file__).resolve().parents[1] / "data"


def load_data(filename):
    return json.loads((DATA / filename).read_text(encoding="utf-8"))


cases = load_data("cases.json")
documents = load_data("rules.json") + load_data("categories.json")


@tool(description="Возвращает описание, категорию и статус заявки по её номеру.")
def get_case(case_id: int) -> dict:
    for case in cases:
        if case["id"] == case_id:
            return case
    return {"error": "Заявка не найдена"}


@tool(description="Ищет правила обработки обращений и категории проблем по русским ключевым словам.")
def search_rules(query: str) -> list:
    keywords = [word[:5] for word in query.lower().split() if len(word) >= 4]
    results = []
    for doc in documents:
        text = (doc["title"] + " " + doc["text"]).lower()
        score = sum(1 for word in keywords if word in text)
        if score > 0:
            results.append((score, doc))

    results.sort(key=lambda item: item[0], reverse=True)
    return [doc for score, doc in results[:2]]
