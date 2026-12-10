from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.config import DATA_DIR
from app.db.models import PrintProduct, PrintOrder
from app.api.schemas import OrderResponse
from app.logic.llm import extract_order


class OrderStorageError(Exception):
    pass


class OrderNotFoundError(Exception):
    pass


def match_product(
    code: str | None,
    db: Session
):
    if code is None:
        return None, "not_provided"

    normalized_code = code.strip().upper()

    product = db.scalar(
        select(PrintProduct).where(
            PrintProduct.code == normalized_code
        )
    )

    if product is None:
        return None, "not_found"

    return product.id, "matched"


def create_order(
    message: str,
    db: Session
) -> OrderResponse:

    result = extract_order(message)

    temp_path = None
    file_path = None
    file_created = False

    try:
        product_id, match_status = match_product(
            result.print_product_code,
            db
        )

        order = PrintOrder(
            original_message=message,
            **result.model_dump(),
            product_id=product_id,
            match_status=match_status
        )

        db.add(order)
        db.flush()
        db.refresh(order)

        response = OrderResponse.model_validate(order)

        file_path = (
            DATA_DIR / f"print_order_{order.id}.json"
        )

        temp_path = (
            DATA_DIR / f".order_{uuid4().hex}.tmp"
        )

        temp_path.write_text(
            response.model_dump_json(indent=2),
            encoding="utf-8"
        )

        temp_path.replace(file_path)
        file_created = True

        db.commit()

        return response

    except (SQLAlchemyError, OSError) as error:

        db.rollback()

        if temp_path is not None:
            temp_path.unlink(missing_ok=True)

        if file_created and file_path is not None:
            file_path.unlink(missing_ok=True)

        raise OrderStorageError(
            "Не удалось сохранить заказ"
        ) from error


def get_orders(db: Session):

    orders = db.scalars(
        select(PrintOrder).order_by(PrintOrder.id)
    ).all()

    return orders


def get_order(
    order_id: int,
    db: Session
):
    order = db.get(PrintOrder, order_id)

    if order is None:
        raise OrderNotFoundError(
            "Заказ не найден"
        )

    return order