import json
import unittest
from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from openai import APIConnectionError, APITimeoutError

from ai.agent import build_graph
from ai.tools import calculate_deposit, get_booking, get_service
from db.seed import init_db
from main import app
from vector_db.embedder import search


class StudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()

    def test_booking(self):
        result = json.loads(get_booking.invoke({"number": " т–101 "}))
        self.assertEqual(result["artist"], "Мира")

    def test_unknown_booking(self):
        self.assertIn("не найдена", get_booking.invoke({"number": "T-999"}))

    def test_service(self):
        self.assertEqual(json.loads(get_service.invoke({"code": "ink-03"}))["price_rub"], 8000)

    def test_policy(self):
        self.assertEqual(search("перенести запись")[0]["source"], "reschedule.md")

    def test_deposit(self):
        result = json.loads(calculate_deposit.invoke({"price": 8000, "percent": 25}))
        self.assertEqual(result, {"deposit_rub": 2000, "remaining_rub": 6000})

    def test_invalid_percent(self):
        self.assertIn("error", calculate_deposit.invoke({"price": 8000, "percent": 110}))

    def test_empty_question(self):
        with TestClient(app) as client:
            self.assertEqual(client.post("/ask", json={"message": " "}).status_code, 422)

    def test_model_errors(self):
        request = httpx.Request("POST", "http://localhost/v1/chat/completions")
        for error, status in [(APIConnectionError(request=request), 503), (APITimeoutError(request), 504)]:
            with self.subTest(status=status), TestClient(app) as client:
                with patch("api.controller.ask_agent_async", side_effect=error):
                    response = client.post("/ask", json={"message": "Привет"})
                self.assertEqual(response.status_code, status)

    def test_graph_cycle(self):
        model = AsyncMock()
        model.ainvoke.side_effect = [
            AIMessage(content="", tool_calls=[{"id": "1", "name": "get_booking", "args": {"number": "T-101"}}]),
            AIMessage(content="Запись подтверждена."),
        ]
        with patch("ai.agent.get_agent", return_value=build_graph(model)), TestClient(app) as client:
            result = client.post("/ask", json={"message": "Какой статус T-101?"})
        self.assertEqual(result.json()["tools"], ["get_booking"])
        self.assertEqual(model.ainvoke.await_count, 2)
