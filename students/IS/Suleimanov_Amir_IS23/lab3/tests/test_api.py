import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from fastapi.testclient import TestClient

from app.api import create_app
from app.database import Index
from app.logic import Assistant, NO_ANSWER
from app.models import ModelFailure

ROOT = Path(__file__).resolve().parents[1]


class ApiTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.model = Mock()
        self.model.embedding_model = "demo"
        self.model.embed.side_effect = lambda texts, query=False: [[1.0, 0.1] for _ in texts]
        self.model.answer.return_value = "Срок регистрации — 45 минут."
        self.service = Assistant(ROOT / "knowledge", Index(Path(folder.name) / "v.db"), self.model)
        self.client = TestClient(create_app(self.service))
        self.addCleanup(self.client.close)
        self.question = {"question": "Когда регистрируют заявку?"}

    def index(self):
        response = self.client.post("/index")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json(), {"documents": 3, "chunks": 11})

    def test_not_indexed_and_validation(self):
        self.assertEqual(self.client.post("/ask", json=self.question).status_code, 409)
        self.model.embed.assert_not_called()
        for bad in ({"question": "  "}, {**self.question, "limit": 0}, {**self.question, "mode": "bad"}):
            self.assertEqual(self.client.post("/ask", json=bad).status_code, 422)

    def test_classic_uses_raw_search_results(self):
        self.index()
        search = self.client.post("/search", json=self.question).json()
        result = self.client.post("/ask", json=self.question).json()
        self.assertEqual(len(result["sources"]), 3)
        self.assertEqual(result["sources"], search["sources"])
        self.assertEqual(result["answer"], self.model.answer.return_value)
        self.model.grade.assert_not_called()

    def test_crag_filters_before_generation(self):
        self.index()
        self.model.grade.return_value = ["irrelevant", "partial", "relevant"]
        result = self.client.post("/ask", json={**self.question, "mode": "crag"}).json()
        self.assertEqual([s["grade"] for s in result["sources"]], ["partial", "relevant"])
        self.assertEqual(result["sources"], self.model.answer.call_args.args[1])
        self.assertEqual(len(result["grades"]), 3)

    def test_no_relevant_chunk_stops_generation(self):
        self.index()
        self.model.grade.return_value = ["partial", "irrelevant", "partial"]
        result = self.client.post("/ask", json={**self.question, "mode": "crag"}).json()
        self.assertEqual(result["answer"], NO_ANSWER)
        self.assertEqual(result["sources"], [])
        self.model.answer.assert_not_called()

    def test_model_failure(self):
        self.index()
        self.model.embed.side_effect = ModelFailure("Не удалось получить эмбеддинг.")
        self.assertEqual(self.client.post("/ask", json=self.question).status_code, 502)
