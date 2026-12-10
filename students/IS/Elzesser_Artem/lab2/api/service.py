import json

from fastapi import HTTPException
from openai import APIConnectionError, APIStatusError, APITimeoutError
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from ai.llm_handler import llm_response
from api.schemas import Extraction
from db.models import PrintOrder, PrintProduct


def _error(status_code: int, code: str, detail: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail={"code": code, "detail": detail})


def parse_json_object(text: str) -> dict:
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("ожидался JSON-объект")
    return data


def normalize_code(code: str | None) -> str | None:
    if code is None:
        return None
    return code.strip().upper() or None


async def create_print_order(db: Session, message: str) -> PrintOrder:
    try:
        raw_text = await llm_response(message)
    except APITimeoutError:
        raise _error(504, "model_timeout", "Превышено время ожидания модели")
    except (APIConnectionError, APIStatusError):
        raise _error(503, "model_unavailable", "Сервер модели недоступен")

    try:
        extracted = Extraction.model_validate(parse_json_object(raw_text))
    except (ValueError, TypeError, ValidationError):
        raise _error(502, "invalid_model_response", "Ответ модели не соответствует схеме")

    code = normalize_code(extracted.print_product_code)
    product = None
    if code is None:
        match_status = "not_provided"
    else:
        product = db.scalar(select(PrintProduct).where(PrintProduct.code == code))
        match_status = "matched" if product is not None else "not_found"

    order = PrintOrder(
        source_text=message,
        category=extracted.category,
        summary=extracted.summary,
        print_product_code=code,
        quantity_text=extracted.quantity_text,
        deadline_text=extracted.deadline_text,
        details=extracted.details,
        print_product_id=product.id if product is not None else None,
        match_status=match_status,
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


def list_print_orders(db: Session) -> list[PrintOrder]:
    return list(db.scalars(select(PrintOrder).order_by(PrintOrder.id.desc())))


def get_print_order(db: Session, order_id: int) -> PrintOrder:
    order = db.get(PrintOrder, order_id)
    if order is None:
        raise _error(404, "not_found", "Заказ не найден")
    return order
