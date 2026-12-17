from database import engine
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from llm import InvalidModelResponse
from models import Review
from openai import APIConnectionError, APIError, APITimeoutError
from schemas import ErrorDetail, ErrorResponse, ReviewCreate, ReviewResponse
from services import create_review
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

app = FastAPI(
    title="Отзывы о товарах",
    description="Обработка отзыва с помощью локальной модели и поиск товара по артикулу.",
    responses={500: {"model": ErrorResponse, "description": "Ошибка базы данных"}},
)


def error_response(status: int, code: str, message: str) -> JSONResponse:
    body = ErrorResponse(detail=ErrorDetail(code=code, message=message))
    return JSONResponse(status_code=status, content=body.model_dump())


@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, error: RequestValidationError):
    if request.method == "POST":
        return error_response(
            422, "invalid_message", "Передайте одно поле message с непустым текстом отзыва."
        )
    return error_response(422, "invalid_id", "ID отзыва должен быть целым числом.")


@app.exception_handler(SQLAlchemyError)
async def database_error(request: Request, error: SQLAlchemyError):
    return error_response(500, "database_error", "Не удалось выполнить запрос к базе данных.")


@app.get("/reviews", response_model=list[ReviewResponse], summary="Получить все отзывы")
def get_reviews():
    with Session(engine) as session:
        query = select(Review).order_by(Review.id)
        return session.scalars(query).all()


@app.get(
    "/reviews/{id}",
    response_model=ReviewResponse,
    summary="Получить отзыв по ID",
    responses={
        404: {"model": ErrorResponse, "description": "Отзыв не найден"},
        422: {"model": ErrorResponse, "description": "Некорректный ID"},
    },
)
def get_review(id: int):
    with Session(engine) as session:
        review = session.get(Review, id)

        if review is None:
            return error_response(404, "review_not_found", "Отзыв не найден")

        return review


@app.post(
    "/reviews",
    response_model=ReviewResponse,
    status_code=201,
    summary="Обработать и сохранить отзыв",
    responses={
        422: {"model": ErrorResponse, "description": "Некорректное сообщение"},
        502: {"model": ErrorResponse, "description": "Некорректный ответ модели"},
        503: {"model": ErrorResponse, "description": "Сервер модели недоступен"},
        504: {"model": ErrorResponse, "description": "Превышено время ожидания модели"},
    },
)
def post_review(data: ReviewCreate):
    """Если артикул отсутствует или неизвестен, отзыв сохраняется без связи с товаром."""
    try:
        with Session(engine) as session:
            return create_review(session, data.message)
    except InvalidModelResponse:
        return error_response(502, "invalid_model_response", "Ответ модели не соответствует схеме отзыва.")
    except APIError as error:
        # Тайм-аут также относится к ошибкам соединения. Проверяем его первым.
        status = getattr(error, "status_code", None)
        if isinstance(error, APITimeoutError) or status in (408, 504):
            return error_response(504, "model_timeout", "Истекло время ожидания ответа модели.")
        if isinstance(error, APIConnectionError) or status == 503:
            return error_response(503, "model_unavailable", "Сервер модели недоступен.")
        return error_response(502, "model_error", "Не удалось получить ответ от модели.")
