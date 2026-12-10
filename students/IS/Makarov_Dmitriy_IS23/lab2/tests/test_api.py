import unittest
from unittest.mock import patch

import httpx

from fastapi.testclient import TestClient
from openai import APIConnectionError, APITimeoutError

from app.main import app
from app.api.schemas import Schema
from app.config import DATA_DIR


client = TestClient(app)

MODEL_REQUEST = httpx.Request(
    "POST",
    "http://localhost:1234/v1/responses"
)

VALID_MESSAGE = {
    "message": "Напечатайте 100 листовок LF-A5."
}


class TestPrintOrders(unittest.TestCase):

    def setUp(self):
        response = client.get("/print-orders")

        self.assertEqual(response.status_code, 200)

        self.orders_before = response.json()

        self.files_before = {
            file.name
            for file in DATA_DIR.glob("print_order_*.json")
        }

    def assert_nothing_saved(self):
        response = client.get("/print-orders")

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            self.orders_before,
            response.json()
        )

        files_after = {
            file.name
            for file in DATA_DIR.glob("print_order_*.json")
        }

        self.assertEqual(
            self.files_before,
            files_after
        )

    def test_get_orders(self):
        with patch(
            "app.logic.llm.client.responses.parse"
        ) as model:

            response = client.get("/print-orders")

            self.assertEqual(response.status_code, 200)

            model.assert_not_called()

    def test_get_order(self):
        order_id = self.orders_before[0]["id"]

        with patch(
            "app.logic.llm.client.responses.parse"
        ) as model:

            response = client.get(
                f"/print-orders/{order_id}"
            )

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["id"], order_id)

            model.assert_not_called()

    def test_order_not_found(self):
        response = client.get("/print-orders/-1")

        self.assertEqual(response.status_code, 404)

    def test_invalid_message(self):
        invalid_requests = [
            {},
            {"message": "   "},
            {"message": 123}
        ]

        with patch(
            "app.logic.llm.client.responses.parse"
        ) as model:

            for body in invalid_requests:
                response = client.post(
                    "/print-orders",
                    json=body
                )

                self.assertEqual(
                    response.status_code,
                    422
                )

            model.assert_not_called()

        self.assert_nothing_saved()

    def test_invalid_model_response(self):
        def invalid_response(*args, **kwargs):
            return Schema.model_validate_json(
                "Некорректный JSON"
            )

        with patch(
            "app.logic.llm.client.responses.parse",
            side_effect=invalid_response
        ):

            response = client.post(
                "/print-orders",
                json=VALID_MESSAGE
            )

            self.assertEqual(response.status_code, 502)

        self.assert_nothing_saved()

    def test_invalid_model_schema(self):
        def invalid_schema(*args, **kwargs):
            return Schema.model_validate_json(
                '{"category": "new_print"}'
            )

        with patch(
            "app.logic.llm.client.responses.parse",
            side_effect=invalid_schema
        ):

            response = client.post(
                "/print-orders",
                json=VALID_MESSAGE
            )

            self.assertEqual(response.status_code, 502)

        self.assert_nothing_saved()

    def test_model_unavailable(self):
        with patch(
            "app.logic.llm.client.responses.parse",
            side_effect=APIConnectionError(
                request=MODEL_REQUEST
            )
        ):

            response = client.post(
                "/print-orders",
                json=VALID_MESSAGE
            )

            self.assertEqual(response.status_code, 503)

        self.assert_nothing_saved()

    def test_model_timeout(self):
        with patch(
            "app.logic.llm.client.responses.parse",
            side_effect=APITimeoutError(
                request=MODEL_REQUEST
            )
        ):

            response = client.post(
                "/print-orders",
                json=VALID_MESSAGE
            )

            self.assertEqual(response.status_code, 504)

        self.assert_nothing_saved()


if __name__ == "__main__":
    unittest.main(verbosity=2)