from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from db.session import Base


class Book(Base):
    __tablename__ = "books"
    code: Mapped[str] = mapped_column(String(16), primary_key=True)
    title: Mapped[str]
    total: Mapped[int]
    available: Mapped[int]
