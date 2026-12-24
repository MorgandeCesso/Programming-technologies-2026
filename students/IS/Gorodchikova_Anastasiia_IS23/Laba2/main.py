from api.controller import ReviewNotFound, router
from api.schemas import ErrorDetail, ErrorResponse
from api.service import InvalidModelResponse
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from openai import APIConnectionError, APIError, APITimeoutError
from sqlalchemy.exc import SQLAlchemyError

app = FastAPI(
    title="Отзывы о товарах",
    description="Обработка отзыва с помощью локальной модели и поиск товара по артикулу.",
    responses={
        500: {"model": ErrorResponse, "description": "Ошибка базы данных"}
    },
)
app.include_router(router)


def error_response(status: int, code: str, message: str) -> JSONResponse:
    body = ErrorResponse(detail=ErrorDetail(code=code, message=message))
    return JSONResponse(status_code=status, content=body.model_dump())


@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, error: RequestValidationError):
    if request.method == "POST":
        return error_response(
            422,
            "invalid_message",
            "Передайте одно поле message с непустым текстом отзыва.",
        )
    return error_response(
        422, "invalid_id", "ID отзыва должен быть целым числом."
    )


@app.exception_handler(SQLAlchemyError)
async def database_error(request: Request, error: SQLAlchemyError):
    return error_response(
        500, "database_error", "Не удалось выполнить запрос к базе данных."
    )


@app.exception_handler(ReviewNotFound)
async def missing_review(request: Request, error: ReviewNotFound):
    return error_response(404, "review_not_found", "Отзыв не найден")


@app.exception_handler(InvalidModelResponse)
async def invalid_response(request: Request, error: InvalidModelResponse):
    return error_response(
        502,
        "invalid_model_response",
        "Ответ модели не соответствует схеме отзыва.",
    )


@app.exception_handler(APIError)
async def model_error(request: Request, error: APIError):
    # Тайм-аут относится к ошибкам соединения.
    status = getattr(error, "status_code", None)
    if isinstance(error, APITimeoutError) or status in (408, 504):
        return error_response(
            504, "model_timeout", "Истекло время ожидания ответа модели."
        )
    if isinstance(error, APIConnectionError) or status == 503:
        return error_response(
            503, "model_unavailable", "Сервер модели недоступен."
        )
    return error_response(
        502, "model_error", "Не удалось получить ответ от модели."
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
