import json
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import config
from app.db.models import Device, Event, Ticket
from app.db.session import SessionLocal, create_tables

SEGMENT = "ЗОКИИ"
VENDOR = "MikroTik"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _devices(events: list[dict]) -> list[Device]:
    hosts = sorted({item["host"] for item in events})
    return [Device(host=host, vendor=VENDOR, segment=SEGMENT) for host in hosts]


def _events(items: list[dict]) -> list[Event]:
    return [
        Event(
            event_id=item["event_id"],
            host=item["host"],
            interface=item.get("interface"),
            trigger_name=item["trigger_name"],
            occurred_at=item["occurred_at"],
            verdict=item["verdict"],
            confidence=item["confidence"],
            data_sufficient=item["data_sufficient"],
            report=item["body"],
        )
        for item in items
    ]


def _tickets(items: list[dict]) -> list[Ticket]:
    result = []
    for item in items:
        final = item["final_code"]
        result.append(
            Ticket(
                ticket_id=item["ticket_id"],
                event_id=item.get("event_id"),
                work_description=item["work_description"],
                equipment_type=final["equipment_type"],
                element=final["element"],
                fault=final["fault"],
                cause=final["cause"],
                executor_cause=item["executor_choice"]["cause"],
                action=item.get("action"),
                status=item["status"],
                confidence=item["confidence"],
                decided_by=item["decision"]["decided_by"],
                review_reasons="; ".join(item.get("review_reasons", [])),
            )
        )
    return result


def seed(session: Session) -> bool:
    if session.scalar(select(func.count()).select_from(Event)):
        return False
    events = _load(config.DEMO_TICKETS_PATH)["tickets"]
    analyses = _load(config.DEMO_ANALYSES_PATH)["analyses"]
    session.add_all(_devices(events))
    session.add_all(_events(events))
    session.flush()
    session.add_all(_tickets(analyses))
    session.commit()
    return True


def init_db() -> bool:
    create_tables()
    with SessionLocal() as session:
        return seed(session)


if __name__ == "__main__":
    print("загружено" if init_db() else "уже есть")
