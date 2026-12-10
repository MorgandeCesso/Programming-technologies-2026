from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, status

from app.db.database import (
    find_edition_id,
    get_all_requests,
    get_request_by_id,
    save_request,
)
from app.schemas import ErrorOut, LibraryRequestOut, MessageInput, StatusType
from app.services.llm import extract_request_data

router = APIRouter(prefix="/library-requests", tags=["Library Requests"])


@router.post(
    "",
    response_model=LibraryRequestOut,
    status_code=status.HTTP_201_CREATED,
    responses={
        422: {"model": ErrorOut},
        502: {"model": ErrorOut},
        503: {"model": ErrorOut},
        504: {"model": ErrorOut},
    },
)
def create_library_request(payload: MessageInput):
    extracted = extract_request_data(payload.message)
    created_at = datetime.now(timezone.utc).isoformat()

    edition_id = None
    if extracted.book_code is None:
        result_status: StatusType = "not_provided"
    else:
        edition_id = find_edition_id(extracted.book_code)
        result_status = "matched" if edition_id is not None else "not_found"

    return save_request(
        created_at=created_at,
        input_text=payload.message,
        extracted=extracted,
        edition_id=edition_id,
        result_status=result_status,
    )


@router.get("", response_model=list[LibraryRequestOut])
def list_library_requests():
    return get_all_requests()


@router.get(
    "/{request_id}",
    response_model=LibraryRequestOut,
    responses={404: {"model": ErrorOut}},
)
def get_library_request(request_id: int):
    record = get_request_by_id(request_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Запрос с ID {request_id} не найден.",
        )
    return record
