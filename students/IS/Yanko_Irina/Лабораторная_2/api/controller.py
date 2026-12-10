from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from api.schemas import MessageIn, LibraryRequestOut
from api.service import create_library_request, get_library_request, list_library_requests
from db.session import get_db

router = APIRouter(prefix="/library-requests", tags=["library-requests"])

@router.post("", status_code=201, response_model=LibraryRequestOut)
async def create_library_request_endpoint(body: MessageIn, db: Session = Depends(get_db)):
    return await create_library_request(db, body.message)

@router.get("", response_model=list[LibraryRequestOut])
def read_library_requests(db: Session = Depends(get_db)):
    return list_library_requests(db)

@router.get("/{request_id}", response_model=LibraryRequestOut)
def read_library_request(request_id: int, db: Session = Depends(get_db)):
    return get_library_request(db, request_id)
