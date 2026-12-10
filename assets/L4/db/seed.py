from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import Equipment, Ticket
from db.session import Base, SessionLocal, engine

EQUIPMENT = (
    ("NS-01", "Насосная станция 1", 2400),
    ("NS-02", "Насосная станция 2", 2100),
    ("KU-24", "Контроллер участка", 900),
)

TICKETS = (
    ("SC 1105", "NS-01", "В работе", 6.5, "2026-11-12"),
    ("SC 1106", "NS-01", "Решено", 0.5, "2026-11-02"),
    ("SC 1108", "NS-02", "Закрыто", 1.5, "2026-11-13"),
    ("SC 1110", "KU-24", "Зарегистрировано", 0, "2026-11-14"),
    ("SC 1111", "NS-02", "В работе", 0, "2026-11-15"),
)


def seed(db: Session) -> None:
    codes = set(db.scalars(select(Equipment.code)))
    for code, name, hourly_rate in EQUIPMENT:
        if code not in codes:
            db.add(Equipment(code=code, name=name, hourly_rate=hourly_rate))

    numbers = set(db.scalars(select(Ticket.number)))
    for number, equipment_code, status, downtime_hours, opened_on in TICKETS:
        if number not in numbers:
            db.add(
                Ticket(
                    number=number,
                    equipment_code=equipment_code,
                    status=status,
                    downtime_hours=downtime_hours,
                    opened_on=opened_on,
                )
            )
    db.commit()


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed(db)
