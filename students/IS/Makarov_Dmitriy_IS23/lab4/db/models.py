from datetime import date

from sqlalchemy import Date, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from db.session import Base


class Institution(Base):

    __tablename__ = "institutions"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)


class Report(Base):

    __tablename__ = "reports"
    __table_args__ = (UniqueConstraint("institution_code", "period"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    institution_code: Mapped[str] = mapped_column(ForeignKey("institutions.code"))
    period: Mapped[str] = mapped_column(String(7),nullable=False)
    due_on: Mapped[date] = mapped_column(Date,nullable=False)
    submitted_on: Mapped[date | None] = mapped_column(Date)
    plan: Mapped[int] = mapped_column(Integer, nullable=False)
    actual: Mapped[int | None] = mapped_column(Integer)