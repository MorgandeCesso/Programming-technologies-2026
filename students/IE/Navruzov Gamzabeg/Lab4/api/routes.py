from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from ai.agent import run_agent
from api.schemas import AskRequest, AskResponse, DocumentItem, IndexResponse
from db.models import RecognizedDocument
from db.session import SessionLocal
from vector_db.embedder import index_documents

router = APIRouter()


@router.get("/health", tags=["System"])
def health_check():
    """Проверяет доступность сервиса и количество записей в БД."""
    with SessionLocal() as db:
        docs_count = len(db.scalars(select(RecognizedDocument.doc_id)).all())
    return {"status": "ok", "documents_in_db": docs_count}


@router.post("/index", response_model=IndexResponse, tags=["Knowledge Base"])
def reindex_knowledge_base():
    """Принудительно переиндексирует документы базы знаний в Qdrant."""
    stats = index_documents(force=True)
    return IndexResponse(**stats)


@router.get("/documents", response_model=list[DocumentItem], tags=["Database"])
def list_documents(status: str | None = None):
    """Возвращает записи обработанных документов из SQLite для контроля."""
    with SessionLocal() as db:
        stmt = select(RecognizedDocument).order_by(RecognizedDocument.doc_id)
        if status:
            stmt = stmt.where(RecognizedDocument.status.ilike(status.strip()))
        rows = db.scalars(stmt).all()
        return [
            DocumentItem(
                doc_id=r.doc_id,
                template_code=r.template_code,
                person_name=r.person_name,
                department=r.department,
                status=r.status,
                analysis_mode_used=r.analysis_mode_used,
                ocr_confidence=r.ocr_confidence,
                error_code=r.error_code,
                processing_seconds=r.processing_seconds,
                folder_location=r.folder_location,
                notes=r.notes,
            )
            for r in rows
        ]


@router.post("/agent/ask", response_model=AskResponse, tags=["Agent"])
async def ask_agent(payload: AskRequest):
    """Отправляет запрос интеллектуальному агенту (LangGraph или LangChain)."""
    try:
        result = await run_agent(message=payload.message, mode=payload.mode)
        return AskResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Ошибка выполнения агента или обращения к локальной LLM: {exc}",
        ) from exc
