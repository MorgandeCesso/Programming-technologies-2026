from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class DocumentTemplate(Base):
    """Профиль (шаблон) документа в модуле DocMind."""

    __tablename__ = "document_templates"

    code: Mapped[str] = mapped_column(String(32), primary_key=True)
    doc_type: Mapped[str] = mapped_column(String(128), nullable=False)
    required_fields: Mapped[str] = mapped_column(Text, nullable=False)
    validation_rule: Mapped[str] = mapped_column(String(256), nullable=False)
    analysis_mode: Mapped[str] = mapped_column(String(64), nullable=False)
    as_is_minutes: Mapped[float] = mapped_column(Float, nullable=False)
    to_be_minutes: Mapped[float] = mapped_column(Float, nullable=False)
    sla_minutes: Mapped[float] = mapped_column(Float, nullable=False)

    documents: Mapped[list["RecognizedDocument"]] = relationship(
        back_populates="template"
    )


class RecognizedDocument(Base):
    """Запись об обработке документа иностранного гражданина в АС «Учёт визитов»."""

    __tablename__ = "recognized_documents"

    doc_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    template_code: Mapped[str] = mapped_column(
        String(32), ForeignKey("document_templates.code"), nullable=False
    )
    person_name: Mapped[str] = mapped_column(String(128), nullable=False)
    department: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    analysis_mode_used: Mapped[str] = mapped_column(String(64), nullable=False)
    ocr_confidence: Mapped[float] = mapped_column(Float, nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(16), nullable=True)
    processing_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    folder_location: Mapped[str] = mapped_column(String(64), nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")

    template: Mapped[DocumentTemplate] = relationship(back_populates="documents")
