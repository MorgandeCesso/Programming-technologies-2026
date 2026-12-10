from sqlalchemy import select

from db.models import Book
from db.session import Base, engine, SessionLocal


BOOKS = [
    ("BK-118", "Лето в пионерском галстуке"),
    ("BK-205", "Всё закончится на нас"),
    ("BK-310", "Шестёрка воронов"),
    ("BK-407", "Четвёртое крыло"),
    ("BK-512", "Гипотеза любви"),
]


def init_db():
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        for code, title in BOOKS:
            if db.scalar(select(Book.id).where(Book.code == code)) is None:
                db.add(Book(code=code, title=title))
        db.commit()
