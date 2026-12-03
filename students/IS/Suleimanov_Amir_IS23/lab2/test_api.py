import json
import unittest
from unittest.mock import patch

import httpx2 as httpx
from fastapi.testclient import TestClient
from openai import OpenAI

from main import app

REQUEST = {"message": "В RM-101 погас светильник."}


class ApiErrors(unittest.TestCase):
    def setUp(self):
        self.client = self.enterContext(TestClient(app))
        listed = self.client.get("/observations")
        self.assertEqual(listed.status_code, 200)
        self.before = listed.json()

    def tearDown(self):
        self.assertEqual(self.client.get("/observations").json(), self.before)

    def test_invalid_input_and_get_do_not_call_model(self):
        with patch("llm.OpenAI", side_effect=AssertionError("Unexpected model call")):
            for body in ({}, {"message": "  "}, {"message": 123}):
                with self.subTest(body=body):
                    response = self.client.post("/observations", json=body)
                    self.assertEqual(response.status_code, 422)
                    self.assertEqual(response.json()["detail"]["code"], "invalid_request")
            self.assertEqual(self.client.get("/observations").status_code, 200)
            self.assertEqual(self.client.get("/observations/0").status_code, 404)

    def test_invalid_model_output_and_network_failures(self):
        invalid_payloads = (
            "not JSON",
            '{"category":"lighting"}',
            json.dumps(dict(category="lighting", summary=" ", room_code=None,
                            observed_object=None, condition_text=None, details=None)),
            json.dumps(dict(category="lighting", summary="light", room_code=None,
                            observed_object=[], condition_text=None, details=None)),
            json.dumps(dict(category="lighting", summary="light", room_code=None,
                            observed_object=None, condition_text=None, details=None,
                            unexpected=True)),
        )

        def respond(request):
            if isinstance(payload, type):
                raise payload("Simulated network failure", request=request)
            return httpx.Response(200, json={
                "id": "test", "object": "chat.completion", "model": "test",
                "created": 0, "choices": [{"index": 0, "finish_reason": "stop",
                                           "message": {"role": "assistant", "content": payload}}],
            })

        for expected, code, payload in [
            *((502, "invalid_model_response", item) for item in invalid_payloads),
            (503, "model_unavailable", httpx.ConnectError),
            (504, "model_timeout", httpx.ReadTimeout),
        ]:
            with self.subTest(status=expected, payload=payload):
                transport = httpx.MockTransport(respond)
                sdk = OpenAI(base_url="http://model.test/v1", api_key="test", max_retries=0,
                             http_client=httpx.Client(transport=transport))
                with patch("llm.OpenAI", return_value=sdk):
                    response = self.client.post("/observations", json=REQUEST)
                self.assertEqual(response.status_code, expected)
                self.assertEqual(response.json()["detail"]["code"], code)


if __name__ == "__main__":
    unittest.main()
