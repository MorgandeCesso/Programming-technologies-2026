from db.models import Service, Order
from db.session import Base, SessionLocal, engine

SERVICES = (
    ("SV-001", "Изготовление изделий на заказ", 3500),
    ("SV-002", "Ремонт одежды", 700),
    ("SV-003", "Ремонт мебели", 1500),
    ("SV-004", "Ремонт бытовой техники", 2200),
    ("SV-012", "Гравировка", 800),
    ("SV-015", "Персонализация изделий", 1200),
)
ORDERS = (
    ("M-104", "SV-003", "Стул", "Выдан"),
    ("M-105", "SV-012", "Фляга", "Готов"),
    ("M-106", "SV-002", "Куртка", "В работе"),
    ("M-107", "SV-004", "Кофемашина", "Принят"),
    ("M-108", "SV-001", "Полка", "В работе"),
    ("M-109", "SV-015", "Ежедневник", "Принят"),
)

def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        for code, name, price in SERVICES:
            if db.get(Service, code) is None:
                db.add(Service(code=code, name=name, base_price=price))
        db.flush()
        for number, code, item, status in ORDERS:
            if db.get(Order, number) is None:
                db.add(Order(number=number, service_code=code, item=item, status=status))
        db.commit()
        