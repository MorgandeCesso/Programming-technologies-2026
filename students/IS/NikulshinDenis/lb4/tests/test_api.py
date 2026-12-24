import httpx
import pytest
import psycopg

from fastapi.testclient import TestClient
from langgraph.errors import GraphRecursionError

from openai import (
    APIConnectionError,
    APITimeoutError
)

from api import main


client = TestClient(main.app)


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_agent(monkeypatch):
    monkeypatch.setattr(
        main,
        "ask_agent",
        lambda question: {
            "answer": "SOH составляет 75%",
            "tools_used": ["calculate_soh"],
            "tool_results": [
                {
                    "name": "calculate_soh",
                    "result": {"soh_percent": 75}
                }
            ]
        }
    )

    response = client.post(
        "/agent",
        json={"question": "Рассчитай SOH"}
    )

    assert response.status_code == 200
    assert response.json()["tools_used"] == [
        "calculate_soh"
    ]


@pytest.mark.parametrize("question", [
    "",
    " ",
    "а",
    "а" * 1001
])
def test_invalid_question(question):
    response = client.post(
        "/agent",
        json={"question": question}
    )

    assert response.status_code == 422


def test_missing_question():
    response = client.post("/agent", json={})

    assert response.status_code == 422


@pytest.mark.parametrize("error, expected", [
    (
        APIConnectionError(
            request=httpx.Request(
                "POST", "http://localhost:1234"
            )
        ),
        503
    ),
    (
        APITimeoutError(
            request=httpx.Request(
                "POST", "http://localhost:1234"
            )
        ),
        504
    ),
    (GraphRecursionError("Recursion limit"), 502),
    (ValueError("Empty response"), 502),
    (psycopg.OperationalError("Database unavailable"), 503),
    (RuntimeError("Internal error"), 500)
])
def test_error_handling(monkeypatch, error, expected):

    def fail(question):
        raise error

    monkeypatch.setattr(main, "ask_agent", fail)

    response = client.post(
        "/agent",
        json={"question": "Проверка агента"}
    )

    assert response.status_code == expected