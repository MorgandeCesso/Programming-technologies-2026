import pytest
import httpx

from fastapi.testclient import TestClient
from openai import APIConnectionError, APITimeoutError

import api.main as api_module


client = TestClient(api_module.app)


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("mode", ["rag", "crag"])
def test_valid_request(monkeypatch, mode):
    def fake_ask_rag(question, mode):
        return {
            "mode": mode,
            "answer": "Тестовый ответ",
            "sources": [],
            "evaluated_chunks": []
        }

    monkeypatch.setattr(
        api_module,
        "ask_rag",
        fake_ask_rag
    )

    response = client.post(
        "/assistant/ask",
        json={
            "question": "Сколько стоит аккумулятор?",
            "mode": mode
        }
    )

    assert response.status_code == 200
    assert response.json()["mode"] == mode
    assert response.json()["answer"] == "Тестовый ответ"


@pytest.mark.parametrize(
    "question",
    ["", " ", "а", "а" * 1001]
)
def test_invalid_question(question):
    response = client.post(
        "/assistant/ask",
        json={
            "question": question,
            "mode": "rag"
        }
    )

    assert response.status_code == 422


def test_invalid_mode():
    response = client.post(
        "/assistant/ask",
        json={
            "question": "Стоимость аккумулятора",
            "mode": "test"
        }
    )

    assert response.status_code == 422


def test_missing_question():
    response = client.post(
        "/assistant/ask",
        json={"mode": "rag"}
    )

    assert response.status_code == 422


def test_model_unavailable(monkeypatch):
    def fake_ask_rag(**kwargs):
        raise APIConnectionError(
            request=httpx.Request(
                "POST",
                "http://localhost:1234/v1/responses"
            )
        )

    monkeypatch.setattr(
        api_module,
        "ask_rag",
        fake_ask_rag
    )

    response = client.post(
        "/assistant/ask",
        json={"question": "Стоимость аккумулятора"}
    )

    assert response.status_code == 503


def test_model_timeout(monkeypatch):
    def fake_ask_rag(**kwargs):
        raise APITimeoutError(
            request=httpx.Request(
                "POST",
                "http://localhost:1234/v1/responses"
            )
        )

    monkeypatch.setattr(
        api_module,
        "ask_rag",
        fake_ask_rag
    )

    response = client.post(
        "/assistant/ask",
        json={"question": "Стоимость аккумулятора"}
    )

    assert response.status_code == 504


def test_invalid_model_response(monkeypatch):
    def fake_ask_rag(**kwargs):
        raise ValueError("Invalid response")

    monkeypatch.setattr(
        api_module,
        "ask_rag",
        fake_ask_rag
    )

    response = client.post(
        "/assistant/ask",
        json={"question": "Стоимость аккумулятора"}
    )

    assert response.status_code == 502