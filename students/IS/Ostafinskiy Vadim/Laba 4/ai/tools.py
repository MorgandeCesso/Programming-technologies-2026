import json
from math import isfinite
from typing import Literal
from langchain.tools import tool
from db.models import Service, Order
from db.session import SessionLocal

def _dump(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False)

@tool
def search_documents(query: str) -> str:
    """Ищет в документах мастерской правила приёма, гарантии, сроки, предоплату и надбавки за срочность."""
    text = query.strip()
    if not text:
        return _dump({"error": "Пустой запрос"})
    from vector_db.embedder import search
    return _dump({"hits": search(text, limit=3)})

@tool
def get_order(number: str) -> str:
    """Возвращает статус, изделие и код услуги по номеру заказа, например M-105."""
    normalized = number.strip().upper().replace("М", "M").replace("–", "-")
    with SessionLocal() as db:
        row = db.get(Order, normalized)
        if row is None:
            return _dump({"error": f"Заказ {normalized} не найден"})
        return _dump({"number": row.number, "service_code": row.service_code, "item": row.item, "status": row.status})
    
@tool
def get_service(code: str) -> str:
    """Возвращает название и минимальную цену услуги по её коду, например SV-003."""
    normalized = code.strip().upper()
    with SessionLocal() as db:
        row = db.get(Service, normalized)
        if row is None:
            return _dump({"error": f"Услуга {normalized} не найдена"})
        return _dump({"code": row.code, "name": row.name, "base_price_rub": row.base_price})
    
@tool
def calculate_cost(base_price: float, percent: float, operation: Literal["surcharge", "deposit"]) -> str:
    """Считает надбавку (surcharge) или предоплату (deposit) в рублях.
    base_price — исходная стоимость, percent — процент от 0 до 100.
    Числа бери из документов, таблиц или вопроса. Функция сама их не ищет."""
    if not all(isfinite(x) for x in (base_price, percent)) or base_price < 0 or not 0 <= percent <= 100:
        return _dump({"error": "Некорректная стоимость или процент"})
    amount = round(base_price * percent / 100, 2)
    if operation == "surcharge":
        return _dump({"base_price_rub": base_price, "percent": percent, "surcharge_rub": amount, "total_rub": round(base_price + amount, 2)})
    if operation == "deposit":
        return _dump({"base_price_rub": base_price, "percent": percent, "deposit_rub": amount, "remaining_rub": round(base_price - amount, 2)})
    return _dump({"error": "Неизвестная операция"})

TOOLS = [search_documents, get_order, get_service, calculate_cost]
