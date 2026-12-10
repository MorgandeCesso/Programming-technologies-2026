from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    CheckConstraint,
    func
)

from app.db.database import Base


class PrintProduct(Base):
    __tablename__ = "print_products"

    id = Column(
        Integer,
        primary_key=True
    )

    code = Column(
        String(50),
        unique=True,
        nullable=False
    )

    name = Column(
        String(200),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "code = upper(btrim(code)) AND code <> ''",
            name="normalized_product_code"
        ),
    )


class PrintOrder(Base):
    __tablename__ = "print_orders"

    id = Column(
        Integer,
        primary_key=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    original_message = Column(
        Text,
        nullable=False
    )

    category = Column(
        String(50),
        nullable=False
    )

    summary = Column(
        Text,
        nullable=False
    )

    print_product_code = Column(
        Text,
        nullable=True
    )

    quantity_text = Column(
        Text,
        nullable=True
    )

    deadline_text = Column(
        Text,
        nullable=True
    )

    details = Column(
        Text,
        nullable=True
    )

    product_id = Column(
        Integer,
        ForeignKey("print_products.id"),
        nullable=True
    )

    match_status = Column(
        String(20),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "category IN "
            "('new_print', 'reprint', 'design_and_print', 'other')",
            name="valid_category"
        ),
        CheckConstraint(
            "match_status IN "
            "('matched', 'not_found', 'not_provided')",
            name="valid_match_status"
        ),
    )