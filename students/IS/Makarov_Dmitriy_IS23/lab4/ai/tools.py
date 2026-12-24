import json
import re

from langchain.tools import tool
from sqlalchemy import select

from db.models import Institution, Report
from db.session import SessionLocal


STATUSES = (
    "Сдан вовремя",
    "Сдан с опозданием",
    "Не сдан",
)


@tool
def search_documents(query: str) -> str:
    """Ищет регламент сдачи отчётности, методику, памятку
    и пояснительные записки.

    Для вопроса о причинах отклонения укажи в запросе
    учреждение и месяц.
    """

    text = query.strip()

    if not text:
        return _dump({
            "error": "Пустой запрос"
        })

    from vector_db.embedder import search

    return _dump({
        "hits": search(text, limit=3)
    })


@tool
def list_institutions() -> str:
    """Возвращает коды и названия всех подведомственных
    учреждений культуры.
    """

    db = SessionLocal()

    try:
        rows = db.scalars(
            select(Institution)
            .order_by(Institution.code)
        ).all()

    finally:
        db.close()

    return _dump({
        "institutions": [
            {
                "code": row.code,
                "name": row.name,
            }
            for row in rows
        ]
    })


@tool
def list_reports(
    period: str,
    institution_code: str = "",
    status: str = "",
) -> str:
    """Возвращает сроки, статусы, план и факт посещений
    за отчётный месяц period (ГГГГ-ММ).

    Пустой institution_code означает все учреждения.
    При необходимости укажи код из справочника.

    Фильтр status необязателен.
    Допустимы «Сдан вовремя», «Сдан с опозданием», «Не сдан».
    """

    month = period.strip()

    if not re.fullmatch(
        r"[0-9]{4}-(0[1-9]|1[0-2])",
        month,
    ):
        return _dump({
            "error": "Укажите отчётный месяц в формате ГГГГ-ММ"
        })

    code = institution_code.strip().upper()

    chosen = status.strip()

    if chosen and chosen not in STATUSES:
        return _dump({
            "error": "Неизвестный статус",
            "allowed": list(STATUSES),
        })

    db = SessionLocal()

    try:
        stmt = (
            select(Report, Institution.name)
            .join(
                Institution,
                Institution.code == Report.institution_code,
            )
            .where(Report.period == month)
            .order_by(Report.institution_code)
        )

        if code:
            stmt = stmt.where(
                Report.institution_code == code
            )

        rows = db.execute(stmt).all()

    finally:
        db.close()

    if not rows:
        return _dump({
            "period": month,
            "reports": [],
            "message": "В реестре нет записей по заданным условиям",
        })

    reports = []

    for row, name in rows:

        if row.submitted_on is None:
            state = "Не сдан"

        elif row.submitted_on <= row.due_on:
            state = "Сдан вовремя"

        else:
            state = "Сдан с опозданием"

        if chosen and chosen != state:
            continue

        reports.append({
            "institution_code": row.institution_code,
            "name": name,
            "status": state,
            "due_on": row.due_on.isoformat(),
            "submitted_on": (
                row.submitted_on.isoformat()
                if row.submitted_on
                else None
            ),
            "plan": row.plan,
            "actual": row.actual,
        })

    return _dump({
        "period": month,
        "reports": reports,
    })


@tool
def calculate_plan(plan: int, actual: int) -> str:
    """Считает выполнение плана посещений в процентах
    и отклонение в посещениях (факт минус план).

    Передавай только известные план и факт.
    Не выполняй расчёт при отсутствии отчёта.
    """

    if plan <= 0 or actual < 0:
        return _dump({
            "error": (
                "План должен быть больше нуля, "
                "факт не может быть отрицательным"
            )
        })

    return _dump({
        "plan": plan,
        "actual": actual,
        "completion_percent": round(
            actual * 100 / plan,
            2,
        ),
        "deviation_visits": actual - plan,
    })


TOOLS = [
    search_documents,
    list_institutions,
    list_reports,
    calculate_plan,
]


def _dump(payload: dict) -> str:
    return json.dumps(
        payload,
        ensure_ascii=False,
    )