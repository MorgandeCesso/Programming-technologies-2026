from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from openai import APIConnectionError, APITimeoutError

from api.schemas import AskImageResponse, AskRequest, AskResponse, IndexResponse
from db.file_storage import LocalImageStorage
from db.qdrant_repo import QdrantRepository
from logic.rag_service import RagService

router = APIRouter()

_repo = QdrantRepository()
_storage = LocalImageStorage()
_rag_service = RagService(repo=_repo, storage=_storage)


@router.post("/index", response_model=IndexResponse, tags=["Knowledge Base"])
async def index_documents():
    """Переиндексирует текстовые документы и изображения в Qdrant."""
    try:
        return await _rag_service.index_knowledge_base()
    except APITimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail="Превышено время ожидания ответа модели",
        ) from exc
    except APIConnectionError as exc:
        raise HTTPException(
            status_code=503,
            detail="Модель недоступна",
        ) from exc


@router.post("/assistant/ask", response_model=AskResponse, tags=["Assistant"])
async def ask_assistant(payload: AskRequest):
    """Классический RAG + текстовый поиск по проиндексированным схемам."""
    try:
        return await _rag_service.ask_text(payload.message)
    except APITimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail="Превышено время ожидания ответа модели",
        ) from exc
    except APIConnectionError as exc:
        raise HTTPException(
            status_code=503,
            detail="Модель недоступна",
        ) from exc


@router.post("/assistant/ask-image", response_model=AskImageResponse, tags=["Assistant"])
async def ask_assistant_with_image(
    file: UploadFile = File(...),
    question: str = Form("Что изображено на экране и что должен сделать оператор?"),
):
    """Мультимодальный RAG: поиск по базе знаний на основе загруженного изображения."""
    if file.content_type not in {"image/png", "image/jpeg", "image/jpg"}:
        raise HTTPException(status_code=400, detail="Поддерживаются только PNG и JPEG.")
    image_bytes = await file.read()
    try:
        return await _rag_service.ask_with_image(
            image_bytes=image_bytes,
            mime_type=file.content_type,
            question=question,
        )
    except APITimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail="Превышено время ожидания ответа модели",
        ) from exc
    except APIConnectionError as exc:
        raise HTTPException(
            status_code=503,
            detail="Модель недоступна",
        ) from exc


@router.get("/storage/images/{filename}", tags=["Storage"])
async def get_stored_image(filename: str):
    """Выдаёт сохранённое изображение по его ключу из Qdrant."""
    path = _storage.get_image_path(filename)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Изображение не найдено.")
    return FileResponse(path)
