import asyncio
import json
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from httpx2 import ConnectError, MockTransport, ReadTimeout, Response
from openai import DefaultAsyncHttpxClient

from app.config import Settings
from app.db import initialize
from app.main import create_app
from app.variant import EXAMPLE_MESSAGE, PRODUCTS, RESOURCE

PAYLOAD = {
    "category": "usability",
    "summary": "Чайник неудобно держать одной рукой из-за скользкой ручки.",
    "product_code": "kt-204",
    "rating_text": "3 из 5",
    "usage_period": "три недели",
    "details": "Особенно мешает, когда чайник полный.",
}


def completion(content: str | None, finish_reason: str = "stop") -> Response:
    return Response(200, json={
        "id": "stub",
        "object": "chat.completion",
        "created": 0,
        "model": "stub",
        "choices": [{
            "index": 0,
            "finish_reason": finish_reason,
            "message": {"role": "assistant", "content": content},
        }],
    })


class ApiTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.path = Path(directory) / "lab2.sqlite3"
        self.produce = AsyncMock(return_value=completion(json.dumps(PAYLOAD)))
        http_client = DefaultAsyncHttpxClient(transport=MockTransport(self.produce), trust_env=False)
        self.enterContext(patch("app.main.DefaultAsyncHttpxClient", return_value=http_client))
        settings = Settings(db_path=self.path, llm_timeout_seconds=0.1)
        self.client = self.enterContext(TestClient(create_app(settings)))

    def assert_error(self, response, status, code):
        self.assertEqual(response.status_code, status, response.text)
        self.assertEqual(response.json()["error"]["code"], code)
        self.assertTrue(response.json()["error"]["message"])

    def post(self, message=EXAMPLE_MESSAGE):
        return self.client.post(RESOURCE, json={"message": message})

    def test_create_and_read_without_calling_model_again(self):
        message = f"  {EXAMPLE_MESSAGE}\n"
        self.produce.return_value = completion(json.dumps(PAYLOAD | {"product_code": " kt-204 "}))
        response = self.post(message)
        self.assertEqual(response.status_code, 201, response.text)
        record = response.json()
        self.assertEqual(record["match_status"], "matched")
        self.assertEqual(record["product_id"], 1)
        self.assertEqual(record["product_code"], " kt-204 ")
        self.assertEqual(record["message"], message)
        self.assertTrue(record["created_at"].endswith("Z"))
        self.assertEqual(self.client.get(RESOURCE).json(), [record])
        self.assertEqual(self.client.get(f"{RESOURCE}/{record['id']}").json(), record)
        self.produce.assert_awaited_once()
        arguments = json.loads(self.produce.call_args.args[0].content)
        self.assertEqual(arguments["messages"][0]["role"], "system")
        self.assertNotIn("KT-204", arguments["messages"][0]["content"])
        self.assertEqual(arguments["messages"][1], {"role": "user", "content": message})
        self.assertTrue(arguments["response_format"]["json_schema"]["strict"])
        schema = arguments["response_format"]["json_schema"]["schema"]
        self.assertEqual(set(schema["required"]), set(PAYLOAD))
        self.assertFalse(schema["additionalProperties"])

    def test_unknown_and_missing_codes_and_idempotent_seed(self):
        for code, expected_status in [("ZZ-918", "not_found"), (None, "not_provided"), ("  ", "not_provided")]:
            with self.subTest(code=code):
                self.produce.return_value = completion(json.dumps(PAYLOAD | {
                    "product_code": code, "usage_period": "  ",
                }))
                response = self.post()
                self.assertEqual(response.status_code, 201, response.text)
                record = response.json()
                self.assertEqual(record["match_status"], expected_status)
                self.assertEqual(record["product_code"], "ZZ-918" if code == "ZZ-918" else None)
                self.assertIsNone(record["product_id"])
                self.assertIsNone(record["usage_period"])

        initialize(self.path)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT code, name FROM products ORDER BY id").fetchall(),
                             list(PRODUCTS))

    def test_invalid_request_never_calls_model(self):
        for value in [{}, {"message": None}, {"message": 17}, {"message": []}, {"message": " \t\r\n"}]:
            with self.subTest(value=value):
                self.assert_error(self.client.post(RESOURCE, json=value), 422, "invalid_request")
        self.produce.assert_not_awaited()
        self.assertEqual(self.client.get(RESOURCE).json(), [])

    def test_missing_id_is_404(self):
        self.assert_error(self.client.get(f"{RESOURCE}/99"), 404, "not_found")
        self.produce.assert_not_awaited()

    def test_invalid_model_output_is_not_saved(self):
        missing_key = {key: value for key, value in PAYLOAD.items() if key != "details"}
        responses = [
            "not JSON",
            "[]",
            json.dumps(missing_key),
            json.dumps(PAYLOAD | {"extra": "unexpected"}),
            json.dumps(PAYLOAD | {"category": "invented"}),
            json.dumps(PAYLOAD | {"summary": "  "}),
            json.dumps(PAYLOAD | {"rating_text": 3}),
            json.dumps(PAYLOAD | {"details": ["unexpected"]}),
            json.dumps(PAYLOAD | {"details": {"unexpected": True}}),
            '{"details":null,' + json.dumps(PAYLOAD)[1:],
            None,
        ]
        for output in responses:
            with self.subTest(output=output):
                self.produce.return_value = completion(output)
                self.assert_error(self.post(), 502, "invalid_model_response")
        for reason in ("length", "content_filter"):
            self.produce.return_value = completion(json.dumps(PAYLOAD), finish_reason=reason)
            self.assert_error(self.post(), 502, "invalid_model_response")
        self.produce.return_value = Response(200, json={"choices": None})
        self.assert_error(self.post(), 502, "invalid_model_response")
        self.assertEqual(self.client.get(RESOURCE).json(), [])

    def test_model_connection_error_and_sdk_timeout(self):
        self.produce.side_effect = ConnectError("Model server unavailable")
        self.assert_error(self.post(), 503, "model_unavailable")
        self.produce.side_effect = ReadTimeout("Model response timed out")
        self.assert_error(self.post(), 504, "model_timeout")
        self.assertEqual(self.produce.await_count, 2)
        self.assertEqual(self.client.get(RESOURCE).json(), [])

    def test_invalid_json_from_model_server_is_not_saved(self):
        self.produce.return_value = Response(200, headers={"content-type": "application/json"}, content="{")
        self.assert_error(self.post(), 502, "invalid_model_response")
        self.assertEqual(self.client.get(RESOURCE).json(), [])

    def test_application_limits_total_model_wait(self):
        async def slow_model(_request):
            await asyncio.sleep(10)

        self.produce.side_effect = slow_model
        self.assert_error(self.post(), 504, "model_timeout")
        self.assertEqual(self.client.get(RESOURCE).json(), [])


if __name__ == "__main__":
    unittest.main()
