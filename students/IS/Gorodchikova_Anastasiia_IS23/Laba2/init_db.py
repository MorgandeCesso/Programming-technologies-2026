"""Создать таблицы и добавить недостающие товары. Запуск из Laba2: python init_db.py."""

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from database import engine
from models import Base, Product


PRODUCTS = [
    {"product_code": "KT-204", "name": "Чайник"},
    {"product_code": "11223344", "name": "Наушники"},
    {"product_code": "MS-105", "name": "Компьютерная мышь"},
    {"product_code": "KB-301", "name": "Клавиатура"},
    {"product_code": "00125", "name": "Монитор"},
]


def init_db() -> None:
    # Создание таблиц и заполнение справочника выполняются в одной транзакции.
    with engine.begin() as connection:
        Base.metadata.create_all(connection)

        # При повторном запуске сохраняем существующие товары без изменений.
        statement = (
            insert(Product)
            .values(PRODUCTS)
            .on_conflict_do_nothing(index_elements=[Product.product_code])
            .returning(Product.id)
        )
        added = connection.execute(statement).all()
        total = connection.scalar(select(func.count()).select_from(Product))

    print(f"Добавлено товаров: {len(added)}. Всего в справочнике: {total}.")


if __name__ == "__main__":
    init_db()
