import json
from decimal import Decimal, ROUND_HALF_UP

from langchain.tools import tool

from db.models import Booking, Service
from db.session import SessionLocal
from vector_db.embedder import search


def dump(**fields):
    return json.dumps(fields, ensure_ascii=False)


@tool
def search_documents(query: str) -> str:
    """Ищет правила тату-студии о предоплате, переносе записи и согласовании эскиза."""
    return dump(hits=search(query))


@tool
def get_booking(number: str) -> str:
    """Узнаёт статус записи, мастера и код услуги по номеру вида T-101."""
    number = number.strip().upper().replace("Т", "T").replace("–", "-")
    with SessionLocal() as db:
        row = db.get(Booking, number)
        if row is None:
            return dump(error=f"Запись {number} не найдена")
        return dump(number=row.number, artist=row.artist, status=row.status, service_code=row.service_code)


@tool
def get_service(code: str) -> str:
    """Возвращает название и цену услуги в рублях по коду вида INK-01."""
    with SessionLocal() as db:
        row = db.get(Service, code.strip().upper())
        if row is None:
            return dump(error=f"Услуга {code} не найдена")
        return dump(code=row.code, name=row.name, price_rub=row.price)


@tool
def calculate_deposit(price: float, percent: float) -> str:
    """Считает предоплату и остаток в рублях по известным цене и проценту предоплаты."""
    price, percent = Decimal(str(price)), Decimal(str(percent))
    if not price.is_finite() or not percent.is_finite() or price < 0 or not 0 <= percent <= 100:
        return dump(error="Проверьте цену и процент")
    deposit = (price * percent / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return dump(deposit_rub=float(deposit), remaining_rub=float(price - deposit))


TOOLS = [search_documents, get_booking, get_service, calculate_deposit]
