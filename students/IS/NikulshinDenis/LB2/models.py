from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


class Room(Base):
    """Справочник помещений."""

    __tablename__ = "rooms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    building: Mapped[str | None] = mapped_column(String(50), nullable=True)
    floor: Mapped[int | None] = mapped_column(Integer, nullable=True)


class Observation(Base):
    """Обработанное сообщение об осмотре помещения."""

    __tablename__ = "observations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)

    # Шесть полей, извлечённых моделью
    category: Mapped[str] = mapped_column(String(20), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    room_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    observed_object: Mapped[str | None] = mapped_column(Text, nullable=True)
    condition_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Связь со справочником и статус сопоставления
    room_id: Mapped[int | None] = mapped_column(ForeignKey("rooms.id"), nullable=True)
    match_status: Mapped[str] = mapped_column(String(20), nullable=False)

    room: Mapped[Room | None] = relationship()
