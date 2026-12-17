import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from langchain.tools import tool

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"

TARIFFS = (
    {"row": "Т-1", "code": "ХВ", "name": "Холодная вода", "price": "54.70", "unit": "м³"},
    {"row": "Т-2", "code": "ГВ", "name": "Горячая вода", "price": "186.40", "unit": "м³"},
    {"row": "Т-3", "code": "ЭЭ", "name": "Электричество", "price": "6.15", "unit": "кВт·ч"},
    {"row": "Т-4", "code": "ОТ", "name": "Отопление", "price": "2450.00", "unit": "Гкал"},
    {"row": "Т-5", "code": "ИН", "name": "Интернет", "price": "350.00", "unit": "месяц"},
)


@tool
def search_documents(query: str) -> str:
    """Ищет фрагменты правил начисления: срок оплаты, пеня, что не входит в квитанцию.

    Вызывай, когда ответ зависит от текста документов, а не от строки тарифа и не от умножения.
    """
    text = query.strip()
    if not text:
        return _dump({"error": "Пустой запрос"})
    needles = _words(text)
    if not needles:
        return _dump({"error": "В запросе нет слова для поиска"})

    hits = []
    for path in sorted(DOCS.glob("*.txt")):
        body = path.read_text(encoding="utf-8").strip()
        haystack = body.lower().replace("ё", "е")
        if any(word in haystack for word in needles):
            hits.append({"file": path.name, "text": body})
    if not hits:
        return _dump({"error": "Ничего не найдено", "query": text})
    return _dump({"hits": hits[:3]})


@tool
def tariff(code: str) -> str:
    """Возвращает номер строки, название, цену и единицу по коду услуги.

    Коды: ХВ, ГВ, ЭЭ, ОТ, ИН. Название вместо кода не подходит.
    """
    normalized = code.strip().upper()
    if not normalized:
        return _dump({"error": "Пустой код услуги"})
    for row in TARIFFS:
        if row["code"] == normalized:
            return _dump(row)
    return _dump({"error": f"Нет услуги {normalized}"})


@tool
def charge(price: float, quantity: float) -> str:
    """Считает сумму услуги: цена за единицу умножается на количество.

    Цену возьми из ответа tariff, если пользователь сам её не назвал.
    Количество бери только из вопроса. Эта функция тарифы не хранит.
    Нулевые и отрицательные значения не считает.
    """
    if price <= 0 or quantity <= 0:
        return _dump({"error": "Цена и количество должны быть больше нуля"})
    price_dec = Decimal(str(price)).quantize(Decimal("0.01"))
    quantity_dec = Decimal(str(quantity))
    amount = (price_dec * quantity_dec).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if quantity_dec == quantity_dec.to_integral():
        quantity_text = str(quantity_dec.to_integral())
    else:
        quantity_text = f"{quantity_dec.quantize(Decimal('0.01'))}"
    return _dump(
        {
            "price": str(price_dec),
            "quantity": quantity_text,
            "amount": str(amount),
        }
    )


TOOLS = [search_documents, tariff, charge]


def _dump(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False)


def _words(text: str) -> list[str]:
    raw = text.lower().replace("ё", "е")
    words = []
    token = []
    for char in raw:
        if char.isalpha():
            token.append(char)
            continue
        if token:
            word = "".join(token)
            if len(word) >= 4:
                words.append(word)
            token = []
    if token:
        word = "".join(token)
        if len(word) >= 4:
            words.append(word)
    return words
