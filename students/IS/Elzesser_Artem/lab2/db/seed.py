from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import PrintProduct
from db.session import Base, SessionLocal, engine

SEED = (
    ("LF-A5", "Листовки формата А5"),
    ("BC-001", "Визитки стандартные"),
    ("PL-A3", "Плакаты формата А3"),
    ("BR-A4", "Брошюры формата А4"),
    ("ST-010", "Наклейки"),
    ("FL-A4", "Листовки формата А4"),
)


def seed_print_products(db: Session) -> None:
    existing = set(db.scalars(select(PrintProduct.code)))
    for code, name in SEED:
        code = code.strip().upper()
        if code not in existing:
            db.add(PrintProduct(code=code, name=name))
    db.commit()


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_print_products(db)
