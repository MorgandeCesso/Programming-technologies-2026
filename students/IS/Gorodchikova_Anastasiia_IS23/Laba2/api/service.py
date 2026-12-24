import json
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from ai.llm import llm_response
from api.schemas import ExtractedReview
from db.models import Product, Review


class InvalidModelResponse(Exception):
    """Модель вернула пустой ответ или нарушила схему отзыва."""


def normalized(text: str) -> str:
    """Сравниваем фрагменты без учёта регистра, лишних пробелов и различия е/ё."""
    return " ".join(text.casefold().replace("ё", "е").split())


def check_facts(data: ExtractedReview, message: str) -> ExtractedReview:
    """Сверяем цитаты модели с исходным отзывом."""
    source = normalized(message)

    def supported(value: str | None) -> str | None:
        if value is None or value.casefold() == "null":
            return None
        # Например, «125» не считается совпадением с «00125».
        pattern = rf"(?<!\w){re.escape(normalized(value))}(?!\w)"
        return value if re.search(pattern, source) else None

    # Артикул должен совпасть целиком, включая дефисы и начальные нули.
    if data.product_code:
        code = data.product_code
        if code.lower() == "null" or not re.search(
            rf"(?<![\w-]){re.escape(code)}(?![\w-])", message, re.IGNORECASE
        ):
            data.product_code = None
    data.rating_text = supported(data.rating_text)
    data.usage_period = supported(data.usage_period)
    data.details = supported(data.details)
    if data.details and normalized(data.details) in normalized(data.summary):
        data.details = None
    return data


def extract_review(message: str) -> ExtractedReview:
    content = llm_response(message)
    if not isinstance(content, str) or not content.strip():
        raise InvalidModelResponse

    try:
        # Парсинг JSON и проверка шести обязательных полей.
        data = json.loads(content)
        review = ExtractedReview.model_validate(data)
    # JSONDecodeError и ValidationError наследуются от ValueError.
    except (ValueError, RecursionError) as error:
        raise InvalidModelResponse from error

    return check_facts(review, message)


def find_product(session: Session, product_code: str | None) -> Product | None:
    if product_code is None:
        return None

    code = product_code.strip().upper()

    query = select(Product).where(Product.product_code == code)

    return session.scalar(query)


def match_product(
    session: Session, product_code: str | None
) -> tuple[Product | None, str]:
    """Вернуть найденный товар и статус сопоставления артикула из отзыва."""
    product = find_product(session, product_code)

    if product_code is None:
        status = "not_provided"
    elif product is None:
        status = "not_found"
    else:
        status = "matched"

    return product, status


def create_review(session: Session, message: str) -> Review:
    if not message.strip():
        raise ValueError("Отзыв не должен быть пустым")

    data = extract_review(message)

    product, status = match_product(session, data.product_code)

    review = Review(
        message=message,
        product=product,
        match_status=status,
        **data.model_dump(),
    )

    session.add(review)
    session.commit()
    session.refresh(review)

    return review


def list_reviews(session: Session) -> list[Review]:
    return list(session.scalars(select(Review).order_by(Review.id)))


def get_review(session: Session, review_id: int) -> Review | None:
    return session.get(Review, review_id)
