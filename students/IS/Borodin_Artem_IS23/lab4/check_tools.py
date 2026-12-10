import json

from agent import charge, search_rules, tariff


def show(title, raw):
    print(f"\n{title}")
    print(json.dumps(json.loads(raw), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    show("Тариф ХВ", tariff.invoke({"service_code": "ХВ"}))
    show("Неизвестный код", tariff.invoke({"service_code": "АА"}))
    show("Пустой код", tariff.invoke({"service_code": "  "}))
    show("Правила: пеня", search_rules.invoke({"query": "когда начисляется пеня"}))
    show("Правила: парковка", search_rules.invoke({"query": "входит ли парковка"}))
    show("Правила: пустой запрос", search_rules.invoke({"query": "  "}))
    show("Сумма 8 м³ по цене 54.70", charge.invoke({"price": 54.70, "quantity": 8}))
    show("Нулевая цена", charge.invoke({"price": 0, "quantity": 8}))
