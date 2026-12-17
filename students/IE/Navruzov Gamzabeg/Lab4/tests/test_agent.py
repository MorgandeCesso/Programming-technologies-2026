import json
from typing import Any

import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult

from ai.agent import build_langchain_agent, build_langgraph_agent, create_llm, run_agent
from ai.tools import (
    calculate_processing_metrics,
    get_document_record,
    list_incidents_and_templates,
    search_documents,
)
from db.session import init_db
from main import app
from vector_db.embedder import index_documents


from pydantic import Field

class ScriptedToolChatModel(BaseChatModel):
    """Тестовая модель с поддержкой bind_tools для проверки цикла ReAct без внешнего сервера."""

    scripted_responses: list[AIMessage]
    bound_tool_names: list[str] = Field(default_factory=list)
    cursor: list[int] = Field(default_factory=lambda: [0])

    @property
    def _llm_type(self) -> str:
        return "scripted-tool-chat"

    def bind_tools(self, tools, **kwargs: Any):
        names = [getattr(t, "name", str(t)) for t in tools]
        return self.model_copy(update={"bound_tool_names": names})

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        idx = min(self.cursor[0], len(self.scripted_responses) - 1)
        self.cursor[0] += 1
        msg = self.scripted_responses[idx].model_copy(deep=True)
        return ChatResult(generations=[ChatGeneration(message=msg)])


@pytest.fixture(scope="module", autouse=True)
def setup_storage():
    init_db()
    index_documents(force=True)


def test_qdrant_search_documents_tool():
    raw = search_documents.invoke({"query": "DM-204 зона MRZ разрешение"})
    data = json.loads(raw)
    assert len(data["hits"]) > 0
    joined = " ".join(hit["text"] for hit in data["hits"])
    assert "DM-204" in joined
    assert "LLaVA" in joined


def test_db_tools_get_and_list():
    doc = json.loads(get_document_record.invoke({"doc_id": "DOC-2026-002"}))
    assert doc["found"] is True
    assert doc["error_code"] == "DM-204"
    assert doc["status"] == "NeedsReview"

    missing = json.loads(get_document_record.invoke({"doc_id": "DOC-9999-999"}))
    assert missing["found"] is False

    incidents = json.loads(
        list_incidents_and_templates.invoke(
            {"status": "Failed", "include_templates": True}
        )
    )
    assert incidents["count"] >= 3
    assert len(incidents["templates"]) == 5


def test_calculate_processing_metrics_tool():
    res = json.loads(
        calculate_processing_metrics.invoke(
            {"template_code": "TPL-PAS-01", "doc_count": 40}
        )
    )
    assert res["as_is_total_minutes"] == 300.0
    assert res["to_be_total_minutes"] == 60.0
    assert res["saved_minutes"] == 240.0
    assert res["saved_percent"] == 80.0
    assert res["within_sla"] is True

    bad = json.loads(
        calculate_processing_metrics.invoke(
            {"template_code": "TPL-UNKNOWN", "doc_count": 5}
        )
    )
    assert "error" in bad


@pytest.mark.anyio
async def test_langgraph_multi_step_react_loop():
    scripted = ScriptedToolChatModel(
        scripted_responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "get_document_record",
                        "args": {"doc_id": "DOC-2026-002"},
                        "id": "call_1",
                        "type": "tool_call",
                    }
                ],
            ),
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "search_documents",
                        "args": {"query": "DM-204"},
                        "id": "call_2",
                        "type": "tool_call",
                    }
                ],
            ),
            AIMessage(
                content="Документ DOC-2026-002 имеет ошибку DM-204. Переключите анализ на Vision (LLaVA 7B) или пересканируйте в 300 DPI."
            ),
        ]
    )
    graph_agent = build_langgraph_agent(llm=scripted)
    result = await run_agent(
        "Проверь документ DOC-2026-002 и подскажи, что делать с ошибкой.",
        mode="langgraph",
        agent_override=graph_agent,
    )
    assert "DM-204" in result["answer"]
    assert [tc["tool"] for tc in result["tool_calls"]] == [
        "get_document_record",
        "search_documents",
    ]


@pytest.mark.anyio
async def test_langchain_create_agent_loop():
    scripted = ScriptedToolChatModel(
        scripted_responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "calculate_processing_metrics",
                        "args": {"template_code": "TPL-PAS-01", "doc_count": 10},
                        "id": "call_calc_1",
                        "type": "tool_call",
                    }
                ],
            ),
            AIMessage(content="Обработка 10 паспортов займёт 15 минут вместо 75 минут."),
        ]
    )
    lc_agent = build_langchain_agent(llm=scripted)
    result = await run_agent(
        "Посчитай экономию для 10 паспортов TPL-PAS-01",
        mode="langchain",
        agent_override=lc_agent,
    )
    assert "15 минут" in result["answer"]
    assert len(result["tool_calls"]) == 1
    assert result["tool_calls"][0]["tool"] == "calculate_processing_metrics"


def test_fastapi_endpoints(monkeypatch):
    async def fake_run_agent(message: str, mode: str | None = None):
        return {
            "answer": f"Тестовый ответ на: {message}",
            "mode": mode or "langgraph",
            "tool_calls": [],
            "steps_count": 2,
        }

    monkeypatch.setattr("api.routes.run_agent", fake_run_agent)

    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["documents_in_db"] >= 7

        docs = client.get("/documents", params={"status": "Failed"})
        assert docs.status_code == 200
        assert len(docs.json()) >= 3

        reidx = client.post("/index")
        assert reidx.status_code == 200
        assert reidx.json()["chunks"] > 0

        ask = client.post(
            "/agent/ask",
            json={"message": "Привет!", "mode": "langgraph"},
        )
        assert ask.status_code == 200
        assert ask.json()["mode"] == "langgraph"
        assert "Тестовый ответ" in ask.json()["answer"]


@pytest.mark.anyio
async def test_direct_answer_without_tools_and_llm_factory():
    llm = create_llm()
    assert llm.max_retries == 0
    assert llm.temperature == 0.2

    scripted = ScriptedToolChatModel(
        scripted_responses=[
            AIMessage(content="Привет! Я ассистент сопровождения модуля DocMind.")
        ]
    )
    graph_agent = build_langgraph_agent(llm=scripted)
    result = await run_agent("Привет!", mode="langgraph", agent_override=graph_agent)
    assert result["tool_calls"] == []
    assert "DocMind" in result["answer"]
