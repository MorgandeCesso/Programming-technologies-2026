import json

from ai.tools import charge, search_documents, tariff


def show(title, raw):
    print(f"\n{title}")
    print(json.dumps(json.loads(raw), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    show("Тариф ХВ", tariff.invoke({"code": "ХВ"}))
    show("Неизвестный код", tariff.invoke({"code": "АА"}))
    show("Пустой код", tariff.invoke({"code": "  "}))
    show("Документы: пеня", search_documents.invoke({"query": "когда начисляется пеня"}))
    show("Документы: парковка", search_documents.invoke({"query": "входит ли парковка"}))
    show("Документы: пустой запрос", search_documents.invoke({"query": "  "}))
    show("Сумма 8 м³ по цене 54.70", charge.invoke({"price": 54.70, "quantity": 8}))
    show("Нулевая цена", charge.invoke({"price": 0, "quantity": 8}))
