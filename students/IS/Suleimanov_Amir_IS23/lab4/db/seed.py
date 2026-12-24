from sqlalchemy.dialects.sqlite import insert

from db.models import Base, Booking, Service
from db.session import SessionLocal, engine


def init_db():
    Base.metadata.create_all(engine)
    with SessionLocal.begin() as db:
        db.execute(insert(Service).on_conflict_do_nothing(), [
            {"code": "INK-01", "name": "Миниатюра", "price": 4000},
            {"code": "INK-02", "name": "Авторский эскиз", "price": 6000},
            {"code": "INK-03", "name": "Сеанс графики", "price": 8000},
        ])
        db.execute(insert(Booking).on_conflict_do_nothing(), [
            {"number": "T-101", "service_code": "INK-01", "artist": "Мира", "status": "Подтверждена"},
            {"number": "T-102", "service_code": "INK-03", "artist": "Лев", "status": "Ожидает предоплаты"},
        ])
