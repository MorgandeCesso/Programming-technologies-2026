from sqlalchemy import Boolean, Float, ForeignKey, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Device(Base):
    __tablename__ = "devices"

    host: Mapped[str] = mapped_column(String(16), primary_key=True)
    vendor: Mapped[str] = mapped_column(String(32))
    segment: Mapped[str] = mapped_column(String(16))


class Event(Base):
    __tablename__ = "events"

    event_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    host: Mapped[str] = mapped_column(ForeignKey("devices.host"))
    interface: Mapped[str | None] = mapped_column(String(64), nullable=True)
    trigger_name: Mapped[str] = mapped_column(String(200))
    occurred_at: Mapped[str] = mapped_column(String(32))
    verdict: Mapped[str] = mapped_column(String(16))
    confidence: Mapped[float] = mapped_column(Float)
    data_sufficient: Mapped[bool] = mapped_column(Boolean)
    report: Mapped[str] = mapped_column(Text)


class Ticket(Base):
    __tablename__ = "tickets"

    ticket_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    event_id: Mapped[str | None] = mapped_column(ForeignKey("events.event_id"), nullable=True)
    work_description: Mapped[str] = mapped_column(Text)
    equipment_type: Mapped[str] = mapped_column(String(32))
    element: Mapped[str] = mapped_column(String(32))
    fault: Mapped[str] = mapped_column(String(32))
    cause: Mapped[str] = mapped_column(String(32))
    executor_cause: Mapped[str | None] = mapped_column(String(32), nullable=True)
    action: Mapped[str | None] = mapped_column(String(32), nullable=True)
    status: Mapped[str] = mapped_column(String(16))
    confidence: Mapped[float] = mapped_column(Float)
    decided_by: Mapped[str] = mapped_column(String(16))
    review_reasons: Mapped[str] = mapped_column(Text)
