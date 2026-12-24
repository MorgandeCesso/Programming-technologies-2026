from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import Institution, Report
from db.session import Base, SessionLocal, engine



INSTITUTIONS = (
    ("MUS-01", "Музей «Полярный свет»"),
    ("LIB-01", "Библиотека «Северная строка»"),
    ("DK-01", "Дом культуры «Снежная сцена»"),
)


REPORTS = (
    (
        "MUS-01",
        "2026-10",
        date(2026, 11, 5),
        date(2026, 11, 5),
        1100,
        1155,
    ),
    (
        "LIB-01",
        "2026-10",
        date(2026, 11, 5),
        date(2026, 11, 3),
        1800,
        1800,
    ),
    (
        "DK-01",
        "2026-10",
        date(2026, 11, 5),
        date(2026, 11, 6),
        800,
        760,
    ),
    (
        "MUS-01",
        "2026-11",
        date(2026, 12, 5),
        date(2026, 12, 4),
        1200,
        1080,
    ),
    (
        "LIB-01",
        "2026-11",
        date(2026, 12, 5),
        date(2026, 12, 7),
        1800,
        1980,
    ),
    (
        "DK-01",
        "2026-11",
        date(2026, 12, 5),
        None,
        900,
        None,
    ),
)


def seed(db: Session) -> None:

    codes = set(
        db.scalars(select(Institution.code))
    )

    for code, name in INSTITUTIONS:
        if code not in codes:
            db.add(
                Institution(
                    code=code,
                    name=name,
                )
            )

    db.flush()

    existing = set(
        db.execute(
            select(
                Report.institution_code,
                Report.period,
            )
        ).tuples()
    )

    for code, period, due_on, submitted_on, plan, actual in REPORTS:

        if (code, period) not in existing:
            db.add(
                Report(
                    institution_code=code,
                    period=period,
                    due_on=due_on,
                    submitted_on=submitted_on,
                    plan=plan,
                    actual=actual,
                )
            )

    db.commit()


def init_db() -> None:

    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        seed(db)