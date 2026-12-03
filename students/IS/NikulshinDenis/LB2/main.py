import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

import llm
from database import Base, SessionLocal, engine, get_db
from models import Observation, Room
from schemas import ErrorOut, MessageIn, ObservationOut
from seed import seed

logger = logging.getLogger("observations")

ERRORS = {
    422: {"model": ErrorOut, "description": "Некорректный запрос (нет message, не строка или пустая строка)"},
    502: {"model": ErrorOut, "description": "Ответ модели не JSON или не соответствует схеме"},
    503: {"model": ErrorOut, "description": "Сервер модели недоступен"},
    504: {"model": ErrorOut, "description": "Модель не ответила за отведённое время"},
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed(db)
    yield


app = FastAPI(title="Осмотр помещений (вариант 7)", lifespan=lifespan)


# ---------- Единый формат ошибок ----------

def error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": code, "message": message})


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    problems = "; ".join(
        f"{'.'.join(str(p) for p in err['loc'] if p != 'body') or 'body'}: {err['msg']}" for err in exc.errors()
    )
    return error(422, "validation_error", problems)


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request, exc: StarletteHTTPException):
    code = "not_found" if exc.status_code == 404 else "http_error"
    return error(exc.status_code, code, str(exc.detail))


@app.exception_handler(llm.LLMError)
async def llm_error_handler(request: Request, exc: llm.LLMError):
    return error(exc.status_code, exc.code, str(exc))


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception):
    logger.exception("Внутренняя ошибка")
    return error(500, "internal_error", "Внутренняя ошибка сервера")


# ---------- Маршруты ----------

def normalize_code(code: str) -> str:
    """Одинаковое правило для кода из сообщения и кода в справочнике: без пробелов по краям, в верхнем регистре."""
    return code.strip().upper()


@app.post("/observations", response_model=ObservationOut, status_code=201, responses=ERRORS)
def create_observation(body: MessageIn, db: Session = Depends(get_db)):
    # 1. Вызов модели + разбор и проверка ответа (ошибки -> 502/503/504, ничего не сохраняется)
    extraction = llm.extract(body.message)

    # 2. Сопоставление кода со справочником (справочник только читаем)
    room_code = normalize_code(extraction.room_code) if extraction.room_code else None
    room = None
    if room_code is None:
        status = "not_provided"
    else:
        room = db.query(Room).filter(Room.code == room_code).first()
        status = "matched" if room else "not_found"

    # 3. Сохранение
    observation = Observation(
        message=body.message,
        category=extraction.category,
        summary=extraction.summary,
        room_code=room_code,
        observed_object=extraction.observed_object,
        condition_text=extraction.condition_text,
        details=extraction.details,
        room_id=room.id if room else None,
        match_status=status,
    )
    try:
        db.add(observation)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise
    db.refresh(observation)
    return observation


@app.get("/observations", response_model=list[ObservationOut])
def list_observations(db: Session = Depends(get_db)):
    return db.query(Observation).order_by(Observation.id).all()


@app.get("/observations/{observation_id}", response_model=ObservationOut, responses={404: {"model": ErrorOut}})
def get_observation(observation_id: int, db: Session = Depends(get_db)):
    observation = db.get(Observation, observation_id)
    if observation is None:
        raise StarletteHTTPException(status_code=404, detail=f"Запись с id={observation_id} не найдена")
    return observation


@app.get("/rooms")
def list_rooms(db: Session = Depends(get_db)):
    """Справочник помещений (только чтение) - удобно проверить, что он не меняется."""
    return [
        {"id": r.id, "code": r.code, "name": r.name, "building": r.building, "floor": r.floor}
        for r in db.query(Room).order_by(Room.id).all()
    ]
