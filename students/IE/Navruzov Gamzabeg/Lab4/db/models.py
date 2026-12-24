from sqlalchemy import Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class ProcessedDocument(Base):
    __tablename__ = "processed_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    doc_code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(128))
    citizenship: Mapped[str] = mapped_column(String(64))
    doc_type: Mapped[str] = mapped_column(String(64))
    doc_number: Mapped[str] = mapped_column(String(32))
    template_name: Mapped[str] = mapped_column(String(64))
    recognition_mode: Mapped[str] = mapped_column(String(32))  # ocr_llama | vision_llava
    issue_date: Mapped[str] = mapped_column(String(10))        # YYYY-MM-DD
    expiry_date: Mapped[str] = mapped_column(String(10))       # YYYY-MM-DD
    status: Mapped[str] = mapped_column(String(32))            # pending_verification | verified | exported | incident
    operator_name: Mapped[str] = mapped_column(String(64))
    shift_date: Mapped[str] = mapped_column(String(10))        # YYYY-MM-DD
    notes: Mapped[str] = mapped_column(String(256))
