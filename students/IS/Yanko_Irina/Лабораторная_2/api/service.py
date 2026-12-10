from fastapi import HTTPException
from openai import APIConnectionError, APIStatusError, APITimeoutError
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session
from ai.llm_handler import llm_response
from db.models import Book, LibraryRequest


def _error(status_code: int, code: str, detail: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail={"code": code, "detail": detail})


def normalize_code(code: str | None) -> str | None:
    if code is None:
        return None
    normalized = code.strip().upper()
    return normalized or None


async def create_library_request(db: Session, message: str) -> LibraryRequest:
    try:
        extracted = await llm_response(message)
    except APITimeoutError:
        raise _error(504, "model_timeout", "Превышено время ожидания модели")
    except (APIConnectionError, APIStatusError):
        raise _error(503, "model_unavailable", "Сервер модели недоступен")

    code = normalize_code(extracted.book_code)
    book = None
    if code is None:
        match_status = "not_provided"
    else:
        book = db.scalar(select(Book).where(Book.code == code))
        match_status = "matched" if book is not None else "not_found"

    request = LibraryRequest(
        original_text=message,
        category=extracted.category,
        summary=extracted.summary,
        book_code=code,
        reader_card=extracted.reader_card,
        requested_period=extracted.requested_period,
        details=extracted.details,
        book_id=book.id if book is not None else None,
        match_status=match_status,
    )
    db.add(request)
    db.commit()
    db.refresh(request)
    return request


def list_library_requests(db: Session) -> list[LibraryRequest]:
    return list(db.scalars(select(LibraryRequest).order_by(LibraryRequest.id.desc())))


def get_library_request(db: Session, request_id: int) -> LibraryRequest:
    request = db.get(LibraryRequest, request_id)
    if request is None:
        raise _error(404, "not_found", "Запись не найдена")
    return request
