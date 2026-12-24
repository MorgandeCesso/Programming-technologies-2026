"""Автономные проверки API. Команда запуска — python -m unittest -v test_api."""

import json
import os
import unittest
from unittest.mock import Mock, patch

import httpx2
from fastapi.testclient import TestClient
from openai import APIConnectionError, APITimeoutError
from sqlalchemy import create_engine, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

# Импорт приложения должен работать и на компьютере без локального .env.
with patch.dict(os.environ, {
    "DB_PORT": "5432",
    "LM_STUDIO_BASE_URL": "http://127.0.0.1:1234/v1",
    "LM_STUDIO_API_KEY": "test-only",
    "LM_STUDIO_MODEL": "test",
    "LM_STUDIO_TIMEOUT": "5",
}):
    import main
    from ai import llm
    from api import controller
    from db.models import Base, Product


def model_reply(**changes):
    fields = {
        "category": "quality",
        "summary": "Хороший звук.",
        "product_code": "KT-204",
        "rating_text": None,
        "usage_period": None,
        "details": None,
    }
    return json.dumps(fields | changes, ensure_ascii=False)


class ReviewApiTests(unittest.TestCase):
    def setUp(self):
        # Один движок на тест. Рабочая PostgreSQL и LM Studio не используются.
        self.db = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
        self.addCleanup(self.db.dispose)
        Base.metadata.create_all(self.db)
        with Session(self.db) as session:
            session.add(Product(id=7, name="Чайник", product_code="KT-204"))
            session.add(Product(id=8, name="Монитор", product_code="00125"))
            session.commit()
        self.enterContext(patch.object(controller, "engine", self.db))
        # Подменяем только HTTP-сервер. SDK сам строит схему и разбирает ответ.
        self.generate = Mock()
        http = self.enterContext(httpx2.Client(transport=httpx2.MockTransport(self.generate)))
        self.enterContext(patch.object(llm, "client", llm.client.with_options(http_client=http)))
        self.api = self.enterContext(TestClient(main.app, raise_server_exceptions=False))

    def reply(self, content, *, finish="stop", refusal=None, empty=False):
        choice = {
            "index": 0,
            "finish_reason": finish,
            "message": {"role": "assistant", "content": content, "refusal": refusal},
        }
        self.generate.return_value = httpx2.Response(200, json={
            "id": "test", "object": "chat.completion", "created": 1, "model": "test",
            "choices": [] if empty else [choice],
        })

    def post(self, message):
        return self.api.post("/reviews", json={"message": message})

    def assert_error(self, response, status, code):
        self.assertEqual(response.status_code, status, response.text)
        detail = response.json()["detail"]
        self.assertEqual(detail["code"], code)
        self.assertTrue(detail["message"])
        self.assertNotIn("PRIVATE_TEST_DATA", response.text)

    def test_create_and_read_without_repeating_request(self):
        message = "  Чайник kt-204 шумит. Пользуюсь неделю. Ставлю 2 из 5.  "
        self.reply(model_reply(product_code=" kt-204 ", summary="Чайник шумит.",
                               rating_text="2 из 5", usage_period="неделю"))
        response = self.post(message)
        self.assertEqual(response.status_code, 201)
        row = response.json()
        self.assertEqual(row["message"], message)
        self.assertEqual(row["product_code"], "kt-204")
        self.assertEqual(row["product_id"], 7)
        self.assertEqual(row["match_status"], "matched")
        self.assertTrue(row["created_at"])
        self.assertEqual(self.api.get("/reviews").json(), [row])
        self.assertEqual(self.api.get(f"/reviews/{row['id']}").json(), row)
        self.generate.assert_called_once()
        messages = json.loads(self.generate.call_args.args[0].content)["messages"]
        self.assertEqual(messages[0]["role"], "system")
        self.assertEqual(messages[1], {"role": "user", "content": message})

    def test_sdk_sends_strict_review_schema(self):
        self.reply(model_reply())
        self.assertEqual(self.post("Чайник KT-204.").status_code, 201)
        request = self.generate.call_args.args[0]
        self.assertEqual(request.url.path, "/v1/chat/completions")
        fmt = json.loads(request.content)["response_format"]
        self.assertEqual(fmt["type"], "json_schema")
        schema = fmt["json_schema"]
        self.assertIs(schema["strict"], True)
        fields = schema["schema"]
        self.assertIs(fields["additionalProperties"], False)
        self.assertEqual(set(fields["required"]), {
            "category", "summary", "product_code", "rating_text", "usage_period", "details",
        })
        self.assertEqual(set(fields["properties"]), set(fields["required"]))
        self.assertEqual(fields["properties"]["category"]["enum"],
                         ["quality", "packaging", "usability", "other"])

    def test_unfinished_or_refused_response_is_not_saved(self):
        for options in ({"finish": "length"}, {"finish": "content_filter"},
                        {"refusal": "Отказ"}):
            with self.subTest(options=options):
                self.reply(model_reply(), **options)
                self.assert_error(self.post("Текст"), 502, "invalid_model_response")
        self.assertEqual(self.api.get("/reviews").json(), [])

    def test_leading_zeros(self):
        self.reply(model_reply(product_code="00125"))
        row = self.post("Монитор 00125. Хороший звук.").json()
        self.assertEqual((row["product_code"], row["product_id"]), ("00125", 8))

    def test_unknown_code_preserved_without_changing_catalog(self):
        self.reply(model_reply(product_code="ZZ-999"))
        response = self.post("Колонки ZZ-999. Хороший звук.")
        self.assertEqual(response.status_code, 201)
        row = response.json()
        self.assertEqual(row["product_code"], "ZZ-999")
        self.assertEqual(row["match_status"], "not_found")
        self.assertIsNone(row["product_id"])
        with Session(self.db) as session:
            products = session.execute(select(Product.product_code, Product.name).order_by(Product.id))
            self.assertEqual(products.all(), [("KT-204", "Чайник"), ("00125", "Монитор")])

    def test_partial_numbers_are_not_an_exact_match(self):
        self.reply(model_reply(product_code="125", usage_period="2 дня", details="null"))
        row = self.post("Монитор 00125. Хороший звук. Пользуюсь 22 дня.").json()
        self.assertEqual(row["match_status"], "not_provided")
        for field in ("product_code", "product_id", "usage_period", "details"):
            self.assertIsNone(row[field])

    def test_code_is_not_a_fragment_of_another_code(self):
        self.reply(model_reply(product_code="KT-204"))
        row = self.post("Чайник KT-204-XL. Хороший звук.").json()
        self.assertIsNone(row["product_id"])
        self.assertIsNone(row["product_code"])
        self.assertEqual(row["match_status"], "not_provided")

    def test_exact_response_fields_and_categories(self):
        for category in ("quality", "packaging", "usability", "other"):
            with self.subTest(category=category):
                self.reply(model_reply(category=category))
                result = self.post("Чайник KT-204.")
                self.assertEqual(result.status_code, 201)
                self.assertEqual(result.json()["category"], category)
                self.assertEqual(set(result.json()), {
                    "category", "summary", "product_code", "rating_text",
                    "usage_period", "details", "id", "created_at", "message",
                    "product_id", "match_status",
                })

    def test_no_code_or_rating(self):
        self.reply(model_reply(product_code=None, usage_period="месяц"))
        row = self.post("Пользуюсь монитором месяц. Хороший звук.").json()
        self.assertEqual(row["match_status"], "not_provided")
        self.assertEqual(row["usage_period"], "месяц")
        for field in ("product_code", "product_id", "rating_text", "details"):
            self.assertIsNone(row[field])

    def test_unsupported_values_and_repeated_details(self):
        self.reply(model_reply(product_code="null", rating_text="4 из 5",
                               usage_period="неделю", details="хороший звук"))
        row = self.post("Хороший звук.").json()
        self.assertEqual(row["match_status"], "not_provided")
        for field in ("product_code", "rating_text", "usage_period", "details"):
            self.assertIsNone(row[field])

    def test_details_must_come_from_review(self):
        message = "У наушников хороший звук. В комплекте чехол."
        for detail, expected in (("В комплекте чехол", "В комплекте чехол"),
                                 ("Чехол красный", None)):
            with self.subTest(detail=detail):
                self.reply(model_reply(product_code=None, details=detail))
                self.assertEqual(self.post(message).json()["details"], expected)

    def test_bad_request_does_not_call_model(self):
        for body in ({}, {"message": 5}, {"message": None}, {"message": "  "},
                     {"message": ""}, {"message": "Текст", "extra": 1}):
            with self.subTest(body=body):
                result = self.api.post("/reviews", json=body)
                self.assert_error(result, 422, "invalid_message")
        self.generate.assert_not_called()
        self.assertEqual(self.api.get("/reviews").json(), [])

    def test_missing_and_invalid_id(self):
        self.assert_error(self.api.get("/reviews/999"), 404, "review_not_found")
        self.assert_error(self.api.get("/reviews/abc"), 422, "invalid_id")
        self.generate.assert_not_called()

    def test_invalid_model_output_is_not_saved(self):
        samples = [
            "PRIVATE_TEST_DATA", "{}", None, "[]", "null", model_reply(category="wrong"),
            model_reply(details={"text": "Текст"}), model_reply(usage_period=" "),
            json.dumps({k: v for k, v in json.loads(model_reply()).items() if k != "details"}),
            model_reply(summary="  "), model_reply(product_code=[]),
            model_reply(rating_text=5), model_reply(details="  "), model_reply(extra=1),
        ]
        for content in samples:
            with self.subTest(content=content):
                self.reply(content)
                self.assert_error(self.post("Текст"), 502, "invalid_model_response")
        self.reply(None, empty=True)
        self.assert_error(self.post("Текст"), 502, "invalid_model_response")
        self.assertEqual(self.api.get("/reviews").json(), [])

    def test_unavailable_model_is_not_saved(self):
        request = httpx2.Request("POST", "http://localhost/v1/chat/completions")
        self.generate.side_effect = APIConnectionError(request=request, message="PRIVATE_TEST_DATA")
        self.assert_error(self.post("Текст"), 503, "model_unavailable")
        self.assertEqual(self.api.get("/reviews").json(), [])

    def test_timeout_is_not_saved(self):
        request = httpx2.Request("POST", "http://localhost/v1/chat/completions")
        self.generate.side_effect = APITimeoutError(request=request)
        self.assert_error(self.post("Текст"), 504, "model_timeout")
        self.assertEqual(self.api.get("/reviews").json(), [])

    def test_database_failure_does_not_expose_details(self):
        with patch.object(Session, "scalars", side_effect=SQLAlchemyError("PRIVATE_TEST_DATA")):
            self.assert_error(self.api.get("/reviews"), 500, "database_error")
        self.generate.assert_not_called()


if __name__ == "__main__":
    unittest.main()
