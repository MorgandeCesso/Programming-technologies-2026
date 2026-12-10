import json

from langchain.tools import tool
from sqlalchemy import select

from db.models import Equipment, Ticket
from db.session import SessionLocal

STATUSES = ("Зарегистрировано", "В работе", "Решено", "Закрыто")


@tool
def search_documents(query: str) -> str:
    """Ищет фрагменты отчётов смен, регламента простоя, памятки кодов и выписки из договора.

    Вызывай, когда ответ зависит от текста документов, а не от строк таблиц.
    """
    text = query.strip()
    if not text:
        return _dump({"error": "Пустой запрос"})
    from vector_db.embedder import search

    return _dump({"hits": search(text, limit=3)})


@tool
def equipment_rate(code: str) -> str:
    """Возвращает название узла и часовую ставку по коду оборудования, например NS-01."""
    normalized = code.strip().upper()
    if not normalized:
        return _dump({"error": "Пустой код оборудования"})

    db = SessionLocal()
    try:
        row = db.scalar(select(Equipment).where(Equipment.code == normalized))
    finally:
        db.close()
    if row is None:
        return _dump({"error": f"Нет оборудования {normalized}"})
    return _dump({"code": row.code, "name": row.name, "hourly_rate": row.hourly_rate})


@tool
def list_tickets(equipment_code: str, status: str = "") -> str:
    """Список обращений по коду оборудования: номер, статус, часы простоя, дата.

    status можно не передавать. Если передан, одно из значений:
    Зарегистрировано, В работе, Решено, Закрыто.
    """
    code = equipment_code.strip().upper()
    if not code:
        return _dump({"error": "Пустой код оборудования"})

    chosen = status.strip()
    if chosen and chosen not in STATUSES:
        return _dump({"error": "Неизвестный статус", "allowed": list(STATUSES)})

    db = SessionLocal()
    try:
        stmt = select(Ticket).where(Ticket.equipment_code == code).order_by(Ticket.number)
        if chosen:
            stmt = stmt.where(Ticket.status == chosen)
        rows = db.scalars(stmt).all()
    finally:
        db.close()

    return _dump(
        {
            "equipment_code": code,
            "tickets": [
                {
                    "number": row.number,
                    "status": row.status,
                    "downtime_hours": row.downtime_hours,
                    "opened_on": row.opened_on,
                }
                for row in rows
            ],
        }
    )


@tool
def downtime_cost(
    hours: float,
    hourly_rate: float,
    penalty_per_hour: float,
    free_hours: float,
) -> str:
    """Считает стоимость простоя по уже найденным числам.

    Первые free_hours часов стоят только hourly_rate.
    Каждый час сверх free_hours стоит hourly_rate плюс penalty_per_hour.
    Все четыре числа бери из других инструментов, эта функция их не хранит.
    """
    if min(hours, hourly_rate, penalty_per_hour, free_hours) < 0:
        return _dump({"error": "Числа не могут быть отрицательными"})
    if free_hours > hours:
        penalized = 0.0
    else:
        penalized = hours - free_hours
    total = hours * hourly_rate + penalized * penalty_per_hour
    return _dump(
        {
            "hours": _num(hours),
            "hourly_rate": _num(hourly_rate),
            "free_hours": _num(free_hours),
            "penalty_per_hour": _num(penalty_per_hour),
            "penalized_hours": _num(penalized),
            "total_rub": _num(total),
        }
    )


TOOLS = [search_documents, equipment_rate, list_tickets, downtime_cost]


def _dump(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False)


def _num(value: float) -> int | float:
    rounded = round(float(value), 2)
    if rounded.is_integer():
        return int(rounded)
    return rounded
