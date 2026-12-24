from db.models import Book
from db.session import Base, SessionLocal, engine

BOOKS = [
    ("BK-118", "Лето в пионерском галстуке", 4, 2),
    ("BK-205", "Всё закончится на нас", 3, 0),
    ("BK-310", "Шестёрка воронов", 5, 1),
    ("BK-407", "Четвёртое крыло", 2, 0),
    ("BK-512", "Гипотеза любви", 3, 3),
]


def init_db():
    Base.metadata.create_all(engine)
    with SessionLocal.begin() as session:
        for code, title, total, available in BOOKS:
            if session.get(Book, code) is None:
                session.add(Book(code=code, title=title, total=total, available=available))

