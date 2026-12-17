import asyncio
import json

import pytest
from langchain_core.messages import AIMessage, ToolMessage
from langgraph.errors import GraphRecursionError

from app.ai import agent, tools
from app.errors import AgentError, AgentLoop


class FakeAgent:
    def __init__(self, messages=None, error=None):
        self.messages = messages or []
        self.error = error
        self.last_input = None

    async def ainvoke(self, payload, config=None):
        self.last_input = payload
        if self.error:
            raise self.error
        return {"messages": self.messages}


def test_get_events_filters(test_db):
    all_rows = json.loads(tools.get_events.invoke({}))["events"]
    assert len(all_rows) == 5

    r2_rows = json.loads(tools.get_events.invoke({"host": "r2"}))["events"]
    assert len(r2_rows) == 3
    assert all(row["host"] == "R2" for row in r2_rows)

    one = json.loads(tools.get_events.invoke({"event_id": "evt-1001"}))["events"]
    assert len(one) == 1
    assert one[0]["verdict"] == "failure"


def test_get_tickets_filters(test_db):
    all_rows = json.loads(tools.get_tickets.invoke({}))["tickets"]
    assert len(all_rows) == 4

    confirmed = json.loads(tools.get_tickets.invoke({"status": "confirmed"}))["tickets"]
    assert len(confirmed) == 1
    assert confirmed[0]["ticket_id"] == "SIR-0c9d77a1"

    third_party = json.loads(tools.get_tickets.invoke({"cause": "third_party"}))["tickets"]
    assert len(third_party) == 2


def test_allowed_causes():
    ok = json.loads(
        tools.allowed_causes.invoke(
            {"equipment_type": "router", "element": "sfp", "fault": "no_signal"}
        )
    )
    codes = [item["code"] for item in ok["causes"]]
    assert "contamination" in codes
    assert "wear" in codes

    bad = json.loads(
        tools.allowed_causes.invoke(
            {"equipment_type": "router", "element": "sfp", "fault": "unknown_fault"}
        )
    )
    assert "error" in bad


def test_score_hypothesis():
    ok = json.loads(
        tools.score_hypothesis.invoke(
            {
                "rule_id": "cable_or_line_break",
                "facts": ["port_oper_down", "ospf_neighbor_down", "syslog_link_down"],
            }
        )
    )
    assert ok["applicable"] is True
    assert ok["score"] == 0.8

    blocked = json.loads(
        tools.score_hypothesis.invoke(
            {
                "rule_id": "cable_or_line_break",
                "facts": ["port_oper_down", "port_admin_down"],
            }
        )
    )
    assert blocked["applicable"] is False

    missing = json.loads(
        tools.score_hypothesis.invoke(
            {"rule_id": "cable_or_line_break", "facts": []}
        )
    )
    assert missing["applicable"] is False
    assert "port_oper_down" in missing["missing"]


def test_search_documents(monkeypatch):
    empty = json.loads(tools.search_documents.invoke({"query": "   "}))
    assert "error" in empty

    monkeypatch.setattr(
        "app.logic.indexing.search",
        lambda query, limit=3: [{"score": 0.9, "source": "regulation", "chunk": 1, "text": "текст"}],
    )
    res = json.loads(tools.search_documents.invoke({"query": "регламент"}))
    assert len(res["hits"]) == 1
    assert res["hits"][0]["source"] == "regulation"


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ask_endpoint_with_fake_agent(client):
    fake = FakeAgent(
        messages=[
            AIMessage(content="", tool_calls=[{"id": "1", "name": "get_events", "args": {"host": "R2"}}]),
            ToolMessage(content='{"events": []}', tool_call_id="1"),
            AIMessage(content="На устройстве R2 зафиксировано 3 события."),
        ]
    )
    agent.set_agent(fake)
    response = client.post("/ask", json={"message": "Что произошло на R2?"})
    assert response.status_code == 200
    data = response.json()
    assert data["answer"] == "На устройстве R2 зафиксировано 3 события."
    assert data["tools"] == [{"name": "get_events", "args": {"host": "R2"}}]


def test_ask_validation_error(client):
    response = client.post("/ask", json={"message": ""})
    assert response.status_code == 422


def test_ask_recursion_error(client):
    agent.set_agent(FakeAgent(error=GraphRecursionError("limit")))
    response = client.post("/ask", json={"message": "Тест"})
    assert response.status_code == 502
    assert response.json()["error"] == "agent_loop"


def test_ask_empty_answer():
    agent.set_agent(FakeAgent(messages=[AIMessage(content="   ")]))
    with pytest.raises(AgentError):
        asyncio.run(agent.ask("Тест"))
    agent.set_agent(None)
