from fastapi import APIRouter
from sqlalchemy.orm import Session

from api import service
from api.schemas import ErrorResponse, ReviewCreate, ReviewResponse
from db.connection import engine

router = APIRouter(prefix="/reviews", tags=["Отзывы"])


class ReviewNotFound(Exception):
    """Запрошенного отзыва нет в базе."""


@router.get("", response_model=list[ReviewResponse], summary="Получить все отзывы")
def get_reviews():
    with Session(engine) as session:
        return service.list_reviews(session)


@router.get(
    "/{id}",
    response_model=ReviewResponse,
    summary="Получить отзыв по ID",
    responses={
        404: {"model": ErrorResponse, "description": "Отзыв не найден"},
        422: {"model": ErrorResponse, "description": "Некорректный ID"},
    },
)
def get_review(id: int):
    with Session(engine) as session:
        review = service.get_review(session, id)

        if review is None:
            raise ReviewNotFound

        return review


@router.post(
    "",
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
    with Session(engine) as session:
        return service.create_review(session, data.message)
