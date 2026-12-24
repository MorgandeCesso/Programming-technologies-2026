from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Product(Base):
    """Справочник товаров. Артикулы храним в верхнем регистре без пробелов по краям."""

    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_code: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]

    __table_args__ = (
        CheckConstraint(
            "product_code <> '' AND product_code = upper(trim(product_code))",
            name="ck_products_code_format",
        ),
        CheckConstraint("trim(name) <> ''", name="ck_products_name"),
    )


class Review(Base):
    """Исходный отзыв, извлечённые сведения и результат поиска товара."""

    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    message: Mapped[str]
    category: Mapped[str]
    summary: Mapped[str]
    product_code: Mapped[str | None]
    rating_text: Mapped[str | None]
    usage_period: Mapped[str | None]
    details: Mapped[str | None]

    # Извлечённый артикул остаётся в отзыве, даже если товара в справочнике нет.
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id"), index=True)
    product: Mapped[Product | None] = relationship()
    match_status: Mapped[str]

    __table_args__ = (
        CheckConstraint("trim(message) <> ''", name="ck_reviews_message"),
        CheckConstraint("trim(summary) <> ''", name="ck_reviews_summary"),
        CheckConstraint(
            "category IN ('quality', 'packaging', 'usability', 'other')",
            name="ck_reviews_category",
        ),
        CheckConstraint(
            "product_code IS NULL OR trim(product_code) <> ''",
            name="ck_reviews_code",
        ),
        CheckConstraint(
            """
            (match_status = 'matched' AND product_code IS NOT NULL AND product_id IS NOT NULL)
            OR (match_status = 'not_found' AND product_code IS NOT NULL AND product_id IS NULL)
            OR (match_status = 'not_provided' AND product_code IS NULL AND product_id IS NULL)
            """,
            name="ck_reviews_match_status",
        ),
    )
