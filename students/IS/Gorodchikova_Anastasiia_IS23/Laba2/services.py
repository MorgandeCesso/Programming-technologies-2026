from database import engine
from llm import extract_review
from models import Product, Review
from sqlalchemy import select
from sqlalchemy.orm import Session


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


if __name__ == "__main__":
    with Session(engine) as session:
        review = create_review(
            session,
            "Пользуюсь наушниками 11223344 один месяц. "
            "Звук отличный, ставлю 5 из 5.",
        )

        print("Отзыв успешно сохранён!")
        print("ID отзыва:", review.id)
        print("Категория:", review.category)
        print("Описание:", review.summary)
        print("Артикул:", review.product_code)
        print("Оценка:", review.rating_text)
        print("Срок использования:", review.usage_period)
        print("ID товара:", review.product_id)
        print("Статус:", review.match_status)
