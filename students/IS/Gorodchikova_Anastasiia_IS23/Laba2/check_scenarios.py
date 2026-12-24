"""Проверка шести отзывов через FastAPI, LM Studio и временные таблицы PostgreSQL."""

import json
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import MetaData, select

from api import controller
from db.connection import engine
from db.models import Base, Product
from init_db import seed_products
from main import app


def check_scenarios():
    # Из сохранённого прогона берём только сообщения и ожидаемые результаты.
    path = Path(__file__).parent / "results" / "model_checks.json"
    cases = json.loads(path.read_text(encoding="utf-8-sig"))["checks"]
    fields = ("category", "product_code", "rating_text", "usage_period", "match_status")
    errors = []

    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            # Все таблицы создаются в схеме текущего соединения. Рабочие таблицы скрыты.
            connection.exec_driver_sql("SET LOCAL search_path TO pg_temp")
            temporary = MetaData()
            for table in Base.metadata.sorted_tables:
                table.to_metadata(temporary, schema="pg_temp")
            temporary.create_all(connection, checkfirst=False)
            first = seed_products(connection)
            second = seed_products(connection)
            assert (first, second) == (5, 0), (first, second)
            catalog = select(Product.id, Product.product_code, Product.name).order_by(Product.id)
            before = connection.execute(catalog).all()
            ids = {code: key for key, code, _ in before}

            # Меняем только подключение к БД. Клиент модели работает как при обычном POST.
            with patch.object(controller, "engine", connection), TestClient(app) as api:
                for case in cases:
                    number = case["scenario"]
                    response = api.post("/reviews", json=case["input"])
                    print(number, response.status_code, response.text)
                    if response.status_code != 201:
                        raise RuntimeError(f"Сценарий {number}: HTTP {response.status_code}")
                    row = response.json()
                    assert row["message"] == case["input"]["message"]
                    assert row["product_id"] == ids.get(case["body"]["product_code"])
                    for field in fields:
                        if row[field] != case["body"][field]:
                            errors.append((number, field, row[field], case["body"][field]))
                    saved = api.get(f"/reviews/{row['id']}")
                    assert saved.status_code == 200 and saved.json() == row
                records = api.get("/reviews")
                assert records.status_code == 200 and len(records.json()) == len(cases)
                assert connection.execute(catalog).all() == before
                assert transaction.is_active
        finally:
            transaction.rollback()

    if errors:
        raise AssertionError(f"Расхождения с ожидаемыми значениями: {errors}")
    print("Сценарии пройдены. Сверьте summary и details с текстом отзыва.")


if __name__ == "__main__":
    check_scenarios()
