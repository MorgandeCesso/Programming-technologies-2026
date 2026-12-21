import json
from datetime import date

from langchain_core.tools import tool
from sqlalchemy import select

from db.models import ProcessedDocument
from db.session import SessionLocal
from vector_db.store import search_docs


def _dump(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False)


@tool
def search_docmind_docs(query: str) -> str:
    """Ищет информацию в документации и регламентах модуля DocMind:
    режимы распознавания (ocr_llama, vision_llava), шаблоны, верификация,
    служба Watchdog, экспорт JSON в АС «Учёт визитов», шифрование AES-256 и безопасность.
    Вызывай, когда ответ зависит от правил и архитектуры системы.
    """
    text = query.strip()
    if not text:
        return _dump({"error": "Пустой поисковый запрос"})
    return _dump({"hits": search_docs(text, limit=3)})


@tool
def get_documents_from_db(
    query: str = "",
    status: str = "",
    operator: str = "",
) -> str:
    """Ищет карточки распознанных документов иностранных граждан в БД модуля DocMind.
    Можно фильтровать по коду документа (например, DOC-203), ФИО, гражданству или номеру (query),
    по статусу (pending_verification, verified, exported, incident) или по фамилии оператора.
    Возвращает количество найденных записей и их подробные поля.
    """
    q = query.strip().lower()
    st = status.strip().lower()
    op = operator.strip().lower()

    db = SessionLocal()
    try:
        rows = db.scalars(select(ProcessedDocument)).all()
    finally:
        db.close()

    matches = []
    for row in rows:
        if q and not (
            q in row.doc_code.lower()
            or q in row.full_name.lower()
            or q in row.citizenship.lower()
            or q in row.doc_number.lower()
            or q in row.doc_type.lower()
        ):
            continue
        if st and row.status.lower() != st:
            continue
        if op and op not in row.operator_name.lower():
            continue

        matches.append(
            {
                "doc_code": row.doc_code,
                "full_name": row.full_name,
                "citizenship": row.citizenship,
                "doc_type": row.doc_type,
                "doc_number": row.doc_number,
                "template_name": row.template_name,
                "recognition_mode": row.recognition_mode,
                "issue_date": row.issue_date,
                "expiry_date": row.expiry_date,
                "status": row.status,
                "operator_name": row.operator_name,
                "shift_date": row.shift_date,
                "notes": row.notes,
            }
        )

    return _dump({"count": len(matches), "records": matches})


@tool
def validate_document_for_export(
    doc_type: str,
    doc_number: str,
    issue_date: str,
    expiry_date: str,
    status: str,
    check_date: str = "",
) -> str:
    """Проверяет готовность распознанного документа к экспорту в АС «Учёт визитов» (1С:Предприятие):
    рассчитывает остаток срока действия документа, проверяет просрочку, корректность дат
    и наличие обязательного статуса верификации (verified).
    Даты передаются в формате YYYY-MM-DD. Если check_date пустой, используется текущая дата.
    """
    try:
        issued = date.fromisoformat(issue_date.strip())
        expires = date.fromisoformat(expiry_date.strip())
        today = date.fromisoformat(check_date.strip()) if check_date.strip() else date.today()
    except ValueError:
        return _dump({"error": "Неверный формат даты. Используй YYYY-MM-DD"})

    issues: list[str] = []
    warnings: list[str] = []

    if len(doc_number.strip()) < 5:
        issues.append("Некорректный или неполный номер документа.")
    if issued > today:
        issues.append("Дата выдачи документа позже текущей даты проверки.")
    if expires <= issued:
        issues.append("Дата окончания срока действия раньше или равна дате выдачи.")

    days_remaining = (expires - today).days
    if days_remaining < 0:
        issues.append(
            f"Срок действия документа ({doc_type}) истёк {abs(days_remaining)} дн. назад ({expires.isoformat()})."
        )
    elif days_remaining <= 30:
        warnings.append(
            f"До окончания срока действия документа осталось всего {days_remaining} дн. (до {expires.isoformat()})."
        )

    normalized_status = status.strip().lower()
    if normalized_status == "exported":
        warnings.append("Документ уже был ранее экспортирован в АС «Учёт визитов».")
    elif normalized_status != "verified":
        issues.append(
            f"Текущий статус '{status}'. По регламенту DocMind экспорт разрешён только после ручной верификации (статус verified)."
        )

    return _dump(
        {
            "can_export": len(issues) == 0,
            "check_date": today.isoformat(),
            "days_remaining": days_remaining,
            "issues": issues,
            "warnings": warnings,
        }
    )


TOOLS = [search_docmind_docs, get_documents_from_db, validate_document_for_export]
