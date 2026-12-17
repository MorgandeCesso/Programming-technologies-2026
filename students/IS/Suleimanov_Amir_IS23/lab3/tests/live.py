"""Сквозная проверка запущенного сервиса с моделями LM Studio."""

import json
import sys

import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8033"
DEADLINE = 300
LIGHT = "В течение какого времени надо зарегистрировать заявку по освещению, если мигает светильник?"
LOCATION = "Где хранится журнал осмотров в лаборатории RM-203?"
MULTI = "Где хранится журнал осмотров в RM-203 и какой статус у карточки МБ-318?"
SALARY = "Какой оклад у лаборанта смены в RM-203?"


def post(path, body=None):
    response = httpx.post(BASE + path, json=body, timeout=DEADLINE, trust_env=False)
    response.raise_for_status()
    return response.json()


def ask(question, mode, limit=3):
    result = post("/ask", {"question": question, "mode": mode, "limit": limit})
    print(json.dumps({"question": question, "mode": mode, "answer": result["answer"],
                      "sources": [f'{s["source"]}#{s["number"]}' for s in result["sources"]],
                      "grades": result["grades"]}, ensure_ascii=False))
    return result


if __name__ == "__main__":
    index = post("/index")
    assert index == {"documents": 3, "chunks": 11}, index
    hits = post("/search", {"question": LOCATION})["sources"]
    assert (hits[0]["source"], hits[0]["number"]) == ("rooms.csv", 3), hits
    classic = ask(LIGHT, "classic")
    assert "45" in classic["answer"] and not classic["grades"], classic
    location = ask(LOCATION, "crag")
    assert "б-3" in location["answer"].lower(), location
    combined = ask(MULTI, "crag", 5)
    assert all(term in combined["answer"].lower() for term in ["б-3", "доработк"]), combined
    assert all(term not in combined["answer"].lower() for term in ["отсутств", "нет сведений"]), combined
    missing = ask(SALARY, "crag")
    assert not missing["sources"] and "нет достаточных сведений" in missing["answer"], missing
    print("OK — индекс, поиск, классический RAG и три сценария CRAG.")
