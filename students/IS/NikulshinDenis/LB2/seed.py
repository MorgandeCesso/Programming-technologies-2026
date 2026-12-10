"""Заполнение справочника помещений. Можно запускать сколько угодно раз:
уже существующие коды не дублируются."""

from database import Base, SessionLocal, engine
from models import Room

ROOMS = [
    {"code": "A-101", "name": "Лекционная аудитория 101", "building": "A", "floor": 1},
    {"code": "A-205", "name": "Учебная аудитория 205", "building": "A", "floor": 2},
    {"code": "B-110", "name": "Компьютерный класс 110", "building": "B", "floor": 1},
    {"code": "B-302", "name": "Кабинет кафедры 302", "building": "B", "floor": 3},
    {"code": "C-014", "name": "Читальный зал библиотеки", "building": "C", "floor": 0},
]


def seed(db) -> int:
    added = 0
    for item in ROOMS:
        if not db.query(Room).filter(Room.code == item["code"]).first():
            db.add(Room(**item))
            added += 1
    db.commit()
    return added


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        added = seed(db)
        total = db.query(Room).count()
    print(f"Добавлено помещений: {added}. Всего в справочнике: {total}.")
