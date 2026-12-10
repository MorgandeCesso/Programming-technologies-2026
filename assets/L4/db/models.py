from sqlalchemy import Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from db.session import Base


class Equipment(Base):
    """Карточка узла. Часовая ставка живёт здесь, в регламент она не пишется."""

    __tablename__ = "equipment"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    hourly_rate: Mapped[int] = mapped_column(Integer, nullable=False)


class Ticket(Base):
    """Обращение сервисной службы."""

    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(primary_key=True)
    number: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    equipment_code: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    downtime_hours: Mapped[float] = mapped_column(Float, nullable=False)
    opened_on: Mapped[str] = mapped_column(String(10), nullable=False)
