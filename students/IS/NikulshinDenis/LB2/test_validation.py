
"""Автотесты: проверка запроса, ответа модели, ошибок и статусов сопоставления.
Модель заменена заглушкой, база - SQLite в памяти. Запуск: pytest -v"""

import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import llm
import main
from database import Base, get_db
from models import Observation, Room
from seed import seed


engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

TestSession = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)


def override_get_db():
    db = TestSession()
    try:
        yield db
    finally:
        db.close()


main.app.dependency_overrides[get_db] = override_get_db
client = TestClient(main.app)


VALID = {
    "category": "lighting",
    "summary": "В аудитории A-205 не горят лампы",
    "room_code": "A-205",
    "observed_object": "лампы над доской",
    "condition_text": "не горят",
    "details": None,
}


@pytest.fixture(autouse=True)
def fresh_db():
    """Создание чистой тестовой базы перед каждым тестом."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    with TestSession() as db:
        seed(db)

    yield


@pytest.fixture
def model(monkeypatch):
    """Заглушка модели для тестирования responses.parse()."""
    state = {
        "calls": 0,
        "answer": json.dumps(VALID),
        "error": None
    }

    def fake_parse(**kwargs):
        state["calls"] += 1

        if state["error"]:
            raise state["error"]

        return SimpleNamespace(
            output_parsed=kwargs["text_format"].model_validate_json(
                state["answer"]
            )
        )

    monkeypatch.setattr(llm.client.responses, "parse", fake_parse)
    return state


def count(model_cls):
    with TestSession() as db:
        return db.query(model_cls).count()


# ---------- Некорректный запрос: 422 ----------

@pytest.mark.parametrize(
    "body",
    [{}, {"message": 123}, {"message": "   "}, {"message": None}]
)
def test_bad_request(model, body):
    response = client.post("/observations", json=body)

    assert response.status_code == 422
    assert response.json()["error"] == "validation_error"
    assert model["calls"] == 0
    assert count(Observation) == 0


# ---------- Некорректный ответ модели: 502 ----------

def with_changes(**changes):
    data = dict(VALID)

    for key, value in changes.items():
        if value is ...:
            data.pop(key)
        else:
            data[key] = value

    return json.dumps(data, ensure_ascii=False)


@pytest.mark.parametrize(
    "answer",
    [
        "это не JSON",
        "[1, 2, 3]",
        with_changes(details=...),
        with_changes(extra_field="лишнее"),
        with_changes(summary="   "),
        with_changes(category="electricity"),
        with_changes(room_code=205),
        with_changes(details=["список", "строк"]),
    ],
)
def test_invalid_model_response(model, answer):
    model["answer"] = answer

    response = client.post(
        "/observations",
        json={"message": "текст"}
    )

    assert response.status_code == 502
    assert response.json()["error"] == "llm_invalid_response"
    assert count(Observation) == 0


# ---------- Модель недоступна / таймаут ----------

def test_model_unavailable(model):
    model["error"] = llm.LLMUnavailable(
        "Сервер модели недоступен"
    )

    response = client.post(
        "/observations",
        json={"message": "текст"}
    )

    assert response.status_code == 503
    assert count(Observation) == 0


def test_model_timeout(model):
    model["error"] = llm.LLMTimeout(
        "Модель не ответила за отведённое время"
    )

    response = client.post(
        "/observations",
        json={"message": "текст"}
    )

    assert response.status_code == 504
    assert count(Observation) == 0


# ---------- Корректные ответы и статусы сопоставления ----------

def test_matched(model):
    response = client.post(
        "/observations",
        json={"message": "В A-205 не горят лампы"}
    )

    assert response.status_code == 201

    data = response.json()

    assert data["match_status"] == "matched"
    assert data["room_id"] is not None


def test_code_normalized(model):
    model["answer"] = with_changes(room_code="  a-205 ")

    data = client.post(
        "/observations",
        json={"message": "текст"}
    ).json()

    assert data["room_code"] == "A-205"
    assert data["match_status"] == "matched"


def test_not_found_does_not_change_rooms(model):
    rooms_before = count(Room)

    model["answer"] = with_changes(room_code="Z-999")

    data = client.post(
        "/observations",
        json={"message": "текст"}
    ).json()

    assert data["match_status"] == "not_found"
    assert data["room_code"] == "Z-999"
    assert data["room_id"] is None
    assert count(Room) == rooms_before


def test_not_provided_and_nulls(model):
    model["answer"] = with_changes(
        room_code=None,
        condition_text=None
    )

    data = client.post(
        "/observations",
        json={"message": "текст"}
    ).json()

    assert data["match_status"] == "not_provided"
    assert data["room_id"] is None
    assert data["condition_text"] is None


def test_empty_string_becomes_null(model):
    model["answer"] = with_changes(
        room_code="",
        details="  "
    )

    data = client.post(
        "/observations",
        json={"message": "текст"}
    ).json()

    assert data["room_code"] is None
    assert data["details"] is None
    assert data["match_status"] == "not_provided"


def test_markdown_wrapper_is_rejected(model):
    model["answer"] = "```json\n" + json.dumps(VALID) + "\n```"

    response = client.post(
        "/observations",
        json={"message": "текст"}
    )

    assert response.status_code == 502
    assert response.json()["error"] == "llm_invalid_response"
    assert count(Observation) == 0


# ---------- Чтение: без вызова модели ----------

def test_read_endpoints(model):
    created = client.post(
        "/observations",
        json={"message": "текст"}
    ).json()

    calls = model["calls"]

    assert client.get("/observations").status_code == 200
    assert len(client.get("/observations").json()) == 1

    assert (
        client.get(f"/observations/{created['id']}").json()["id"]
        == created["id"]
    )

    assert model["calls"] == calls


def test_not_found_record():
    response = client.get("/observations/9999")

    assert response.status_code == 404
    assert response.json()["error"] == "not_found"
