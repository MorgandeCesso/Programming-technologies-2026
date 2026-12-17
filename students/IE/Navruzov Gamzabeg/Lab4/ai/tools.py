import json
from typing import Any

from langchain_core.tools import tool
from sqlalchemy import select

from db.models import DocumentTemplate, RecognizedDocument
from db.session import SessionLocal


def _dump(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False)


@tool
def search_documents(query: str) -> str:
    """Ищет фрагменты регламента АС «Учёт визитов», руководства оператора DocMind, кодов ошибок (DM-101..DM-404), архитектуры моделей (Llama 3.2, LLaVA 7B) и структуры ГИВЦ/ОАУЗ.

    Вызывай, когда ответ зависит от текста нормативных документов, описаний ошибок или архитектуры, а не от строк таблиц БД.
    """
    text = query.strip()
    if not text:
        return _dump({"error": "Пустой поисковый запрос"})

    from vector_db.embedder import search

    hits = search(text, limit=3)
    return _dump({"query": text, "hits": hits})


@tool
def get_document_record(doc_id: str) -> str:
    """Читает карточку документа из таблицы recognized_documents по его идентификатору (например, DOC-2026-002) или по части ФИО.

    Вызывай, когда пользователь спрашивает про статус, ошибку или параметры конкретного документа.
    """
    normalized = doc_id.strip()
    if not normalized:
        return _dump({"error": "Не указан идентификатор документа"})

    db = SessionLocal()
    try:
        row = db.scalar(
            select(RecognizedDocument).where(
                RecognizedDocument.doc_id == normalized.upper()
            )
        )
        if row is None:
            row = db.scalar(
                select(RecognizedDocument).where(
                    RecognizedDocument.person_name.ilike(f"%{normalized}%")
                )
            )
        if row is None:
            return _dump({"found": False, "query": normalized, "error": "Документ не найден"})

        template = db.scalar(
            select(DocumentTemplate).where(DocumentTemplate.code == row.template_code)
        )
        return _dump(
            {
                "found": True,
                "doc_id": row.doc_id,
                "template_code": row.template_code,
                "doc_type": template.doc_type if template else None,
                "person_name": row.person_name,
                "department": row.department,
                "status": row.status,
                "analysis_mode_used": row.analysis_mode_used,
                "ocr_confidence": row.ocr_confidence,
                "error_code": row.error_code,
                "processing_seconds": row.processing_seconds,
                "folder_location": row.folder_location,
                "notes": row.notes,
            }
        )
    finally:
        db.close()


@tool
def list_incidents_and_templates(
    status: str = "",
    error_code: str = "",
    include_templates: bool = False,
) -> str:
    """Возвращает список документов из таблицы recognized_documents (с фильтром по status или error_code) и при необходимости справочник шаблонов document_templates.

    Вызывай, когда нужно посмотреть очередь инцидентов (/incidents_failed), список документов со статусом Failed/NeedsReview или каталог шаблонов TPL-*.
    """
    db = SessionLocal()
    try:
        stmt = select(RecognizedDocument).order_by(RecognizedDocument.doc_id)
        if status.strip():
            stmt = stmt.where(RecognizedDocument.status.ilike(status.strip()))
        if error_code.strip():
            stmt = stmt.where(
                RecognizedDocument.error_code == error_code.strip().upper()
            )

        docs = db.scalars(stmt).all()
        result: dict[str, Any] = {
            "count": len(docs),
            "documents": [
                {
                    "doc_id": d.doc_id,
                    "template_code": d.template_code,
                    "person_name": d.person_name,
                    "status": d.status,
                    "error_code": d.error_code,
                    "ocr_confidence": d.ocr_confidence,
                    "folder_location": d.folder_location,
                }
                for d in docs
            ],
        }

        if include_templates:
            templates = db.scalars(
                select(DocumentTemplate).order_by(DocumentTemplate.code)
            ).all()
            result["templates"] = [
                {
                    "code": t.code,
                    "doc_type": t.doc_type,
                    "analysis_mode": t.analysis_mode,
                    "as_is_minutes": t.as_is_minutes,
                    "to_be_minutes": t.to_be_minutes,
                    "sla_minutes": t.sla_minutes,
                }
                for t in templates
            ]
        return _dump(result)
    finally:
        db.close()


# Нормативы времени (AS-IS вручную vs TO-BE DocMind) и требования к ресурсам по профилям шаблонов
_TEMPLATE_NORMS: dict[str, dict[str, Any]] = {
    "TPL-PAS-01": {
        "doc_type": "Паспорт иностранного гражданина",
        "as_is_min": 7.5,
        "to_be_min": 1.5,
        "sla_min": 2.0,
        "default_mode": "ocr_llama3.2",
    },
    "TPL-MIG-02": {
        "doc_type": "Миграционная карта",
        "as_is_min": 5.0,
        "to_be_min": 1.0,
        "sla_min": 1.5,
        "default_mode": "ocr_llama3.2",
    },
    "TPL-PAT-03": {
        "doc_type": "Патент / Разрешение на работу",
        "as_is_min": 9.0,
        "to_be_min": 2.2,
        "sla_min": 3.0,
        "default_mode": "vision_llava",
    },
    "TPL-REG-04": {
        "doc_type": "Уведомление о прибытии / Регистрация",
        "as_is_min": 8.0,
        "to_be_min": 1.8,
        "sla_min": 2.5,
        "default_mode": "ocr_llava",
    },
    "TPL-LST-05": {
        "doc_type": "Списки командированных (табличный PDF/DOCX)",
        "as_is_min": 22.0,
        "to_be_min": 3.5,
        "sla_min": 5.0,
        "default_mode": "ocr_llama3.2",
    },
}


@tool
def calculate_processing_metrics(
    template_code: str,
    doc_count: int,
    mode: str = "auto",
) -> str:
    """Рассчитывает трудозатраты обработки пакета документов (AS-IS vs TO-BE), экономию времени, соответствие SLA и оценку VRAM для выбранного шаблона (TPL-PAS-01..TPL-LST-05).

    Вызывай для расчётов времени, экономии трудозатрат или оценки ресурсов без запроса к таблицам БД.
    """
    code = template_code.strip().upper()
    if code not in _TEMPLATE_NORMS:
        return _dump(
            {
                "error": f"Неизвестный код шаблона: {code}",
                "available_codes": sorted(_TEMPLATE_NORMS.keys()),
            }
        )
    if doc_count <= 0:
        return _dump({"error": "Количество документов должно быть больше 0"})

    norm = _TEMPLATE_NORMS[code]
    selected_mode = norm["default_mode"] if mode.strip().lower() in {"", "auto"} else mode.strip().lower()

    # Vision (LLaVA 7B) чуть медленнее текстового OCR+Llama 3.2 и требует ~6 ГБ VRAM
    mode_factor = 1.25 if "vision" in selected_mode or "llava" in selected_mode else 1.0
    if selected_mode == norm["default_mode"]:
        mode_factor = 1.0

    as_is_total_min = round(norm["as_is_min"] * doc_count, 2)
    to_be_total_min = round(norm["to_be_min"] * mode_factor * doc_count, 2)
    sla_limit_min = round(norm["sla_min"] * doc_count, 2)
    saved_min = round(as_is_total_min - to_be_total_min, 2)
    saved_percent = round((saved_min / as_is_total_min) * 100.0, 1) if as_is_total_min else 0.0
    within_sla = to_be_total_min <= sla_limit_min
    estimated_vram_gb = 6.0 if ("vision" in selected_mode or "llava" in selected_mode) else 0.0

    return _dump(
        {
            "template_code": code,
            "doc_type": norm["doc_type"],
            "doc_count": doc_count,
            "analysis_mode": selected_mode,
            "as_is_total_minutes": as_is_total_min,
            "to_be_total_minutes": to_be_total_min,
            "sla_limit_minutes": sla_limit_min,
            "within_sla": within_sla,
            "saved_minutes": saved_min,
            "saved_hours": round(saved_min / 60.0, 2),
            "saved_percent": saved_percent,
            "estimated_vram_gb": estimated_vram_gb,
        }
    )


TOOLS = [
    search_documents,
    get_document_record,
    list_incidents_and_templates,
    calculate_processing_metrics,
]
