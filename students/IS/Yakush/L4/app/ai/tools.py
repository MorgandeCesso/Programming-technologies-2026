import json
from functools import lru_cache

import yaml
from langchain.tools import tool
from sqlalchemy import select

from app import config
from app.db.models import Event, Ticket
from app.db.session import SessionLocal
from app.logic import indexing


def _dump(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False)


@lru_cache(maxsize=1)
def _classifier() -> dict:
    return yaml.safe_load(config.CLASSIFIER_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _rules() -> dict:
    data = yaml.safe_load(config.RULES_PATH.read_text(encoding="utf-8"))
    return {rule["id"]: rule for rule in data["rules"]}


def _event_row(event: Event) -> dict:
    return {
        "event_id": event.event_id,
        "host": event.host,
        "interface": event.interface,
        "trigger_name": event.trigger_name,
        "occurred_at": event.occurred_at,
        "verdict": event.verdict,
        "confidence": event.confidence,
        "data_sufficient": event.data_sufficient,
        "report": event.report,
    }


def _ticket_row(ticket: Ticket) -> dict:
    return {
        "ticket_id": ticket.ticket_id,
        "event_id": ticket.event_id,
        "work_description": ticket.work_description,
        "equipment_type": ticket.equipment_type,
        "element": ticket.element,
        "fault": ticket.fault,
        "cause": ticket.cause,
        "executor_cause": ticket.executor_cause,
        "action": ticket.action,
        "status": ticket.status,
        "confidence": ticket.confidence,
        "decided_by": ticket.decided_by,
        "review_reasons": ticket.review_reasons,
    }


@tool
def search_documents(query: str) -> str:
    """Ищет фрагменты регламента диагностики, правил, классификатора причин и справочника терминов.

    Вызывай, когда ответ зависит от текста документов, а не от строк таблиц.
    """
    text = query.strip()
    if not text:
        return _dump({"error": "Пустой запрос"})
    return _dump({"hits": indexing.search(text, limit=config.SEARCH_LIMIT)})


@tool
def get_events(host: str = "", event_id: str = "", verdict: str = "") -> str:
    """Читает события мониторинга из таблицы.

    Фильтры необязательные и сочетаются: host (например R2), event_id (например evt-1001),
    verdict (failure, warning или normal). Без фильтров вернёт все события.
    """
    query = select(Event).order_by(Event.occurred_at)
    if host.strip():
        query = query.where(Event.host == host.strip().upper())
    if event_id.strip():
        query = query.where(Event.event_id == event_id.strip())
    if verdict.strip():
        query = query.where(Event.verdict == verdict.strip().lower())
    with SessionLocal() as session:
        rows = session.scalars(query.limit(config.MAX_ROWS)).all()
        return _dump({"events": [_event_row(row) for row in rows]})


@tool
def get_tickets(status: str = "", cause: str = "", event_id: str = "") -> str:
    """Читает закрытые заявки с итоговыми кодами классификатора.

    Фильтры необязательные: status (confirmed или needs_review), cause (код причины,
    например third_party), event_id. Без фильтров вернёт все заявки.
    """
    query = select(Ticket).order_by(Ticket.ticket_id)
    if status.strip():
        query = query.where(Ticket.status == status.strip())
    if cause.strip():
        query = query.where(Ticket.cause == cause.strip())
    if event_id.strip():
        query = query.where(Ticket.event_id == event_id.strip())
    with SessionLocal() as session:
        rows = session.scalars(query.limit(config.MAX_ROWS)).all()
        return _dump({"tickets": [_ticket_row(row) for row in rows]})


@tool
def allowed_causes(equipment_type: str, element: str, fault: str) -> str:
    """Возвращает допустимые причины для неисправности по классификатору.

    Аргументы это коды латиницей: equipment_type (router, switch, cable_line, node),
    element (например sfp, port, cable) и fault (например no_signal, break).
    """
    data = _classifier()
    names = {item["code"]: item["name"] for item in data["causes"]}
    for equipment in data["equipment_types"]:
        if equipment["code"] != equipment_type.strip():
            continue
        for item in equipment["elements"]:
            if item["code"] != element.strip():
                continue
            for entry in item["faults"]:
                if entry["code"] == fault.strip():
                    return _dump(
                        {
                            "fault": entry["name"],
                            "causes": [{"code": code, "name": names[code]} for code in entry["causes"]],
                        }
                    )
            return _dump({"error": "Неисправность не найдена", "faults": [e["code"] for e in item["faults"]]})
        return _dump({"error": "Элемент не найден", "elements": [e["code"] for e in equipment["elements"]]})
    return _dump({"error": "Тип оборудования не найден", "types": [e["code"] for e in data["equipment_types"]]})


@tool
def score_hypothesis(rule_id: str, facts: list[str]) -> str:
    """Считает оценку гипотезы по правилу диагностики и списку найденных фактов.

    rule_id это идентификатор правила, например cable_or_line_break. facts это коды фактов,
    например port_oper_down, ospf_neighbor_down, syslog_link_down.
    Оценка равна базовой плюс надбавки за факты, не больше 1.0.
    """
    rules = _rules()
    rule = rules.get(rule_id.strip())
    if rule is None:
        return _dump({"error": "Правило не найдено", "rules": sorted(rules)})
    present = set(facts)
    missing = [fact for fact in rule["require_all"] if fact not in present]
    if missing:
        return _dump({"rule": rule["id"], "applicable": False, "reason": "нет обязательных фактов", "missing": missing})
    blocked = [fact for fact in rule.get("exclude_if", []) if fact in present]
    if blocked:
        return _dump({"rule": rule["id"], "applicable": False, "reason": "есть исключающие факты", "blocked_by": blocked})
    boosts = {fact: value for fact, value in rule.get("boost_if", {}).items() if fact in present}
    score = min(1.0, round(rule["base_score"] + sum(boosts.values()), 2))
    return _dump(
        {
            "rule": rule["id"],
            "title": rule["title"],
            "applicable": True,
            "base_score": rule["base_score"],
            "boosts": boosts,
            "score": score,
            "verdict": rule["verdict"],
            "checks": rule.get("checks", []),
        }
    )


TOOLS = [search_documents, get_events, get_tickets, allowed_causes, score_hypothesis]
