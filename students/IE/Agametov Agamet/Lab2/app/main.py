from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from openai import AsyncOpenAI, DefaultAsyncHttpxClient
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException

from app.config import Settings
from app.db import get_record, initialize, list_records, save_record
from app.llm import ModelError, extract
from app.schemas import CreateMessage, ErrorEnvelope, Record
from app.variant import RESOURCE, TITLE


def error_response(status_code: int, code: str, message: str, headers=None) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message}},
        headers=headers,
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        await run_in_threadpool(initialize, settings.db_path)
        async with AsyncOpenAI(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            http_client=DefaultAsyncHttpxClient(trust_env=False),
            timeout=settings.llm_timeout_seconds,
            max_retries=0,
        ) as client:
            app.state.llm_client = client
            yield

    app = FastAPI(title=TITLE, version="1.0.0", lifespan=lifespan)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, error: RequestValidationError):
        message = "Проверьте тело запроса и параметры пути."
        if any(issue["loc"][:2] == ("body", "message") for issue in error.errors()):
            message = "Поле message должно быть непустой строкой."
        return error_response(422, "invalid_request", message)

    @app.exception_handler(ModelError)
    async def model_error(_request: Request, error: ModelError):
        return error_response(error.status_code, error.code, str(error))

    @app.exception_handler(HTTPException)
    async def http_error(_request: Request, error: HTTPException):
        errors = {
            404: ("not_found", "Запись или маршрут не найдены."),
            405: ("method_not_allowed", "Метод для этого маршрута не поддерживается."),
        }
        code, message = errors.get(error.status_code, ("http_error", "Запрос не выполнен."))
        return error_response(error.status_code, code, message, error.headers)

    @app.exception_handler(Exception)
    async def internal_error(_request: Request, _error: Exception):
        return error_response(500, "internal_error", "Внутренняя ошибка сервиса.")

    @app.post(
        RESOURCE,
        status_code=status.HTTP_201_CREATED,
        summary="Обработать и сохранить сообщение",
        responses={
            422: {"model": ErrorEnvelope, "description": "Неверное тело запроса"},
            502: {"model": ErrorEnvelope, "description": "Невалидный ответ модели"},
            503: {"model": ErrorEnvelope, "description": "Сервер модели недоступен"},
            504: {"model": ErrorEnvelope, "description": "Тайм-аут модели"},
        },
    )
    async def create_record(body: CreateMessage, request: Request) -> Record:
        extracted = await extract(request.app.state.llm_client, settings, body.message)
        return await run_in_threadpool(save_record, settings.db_path, body.message, extracted)

    @app.get(RESOURCE, summary="Получить сохранённые сообщения")
    def read_records() -> list[Record]:
        return list_records(settings.db_path)

    @app.get(
        RESOURCE + "/{id}",
        summary="Получить сообщение по ID",
        responses={
            404: {"model": ErrorEnvelope, "description": "Запись не найдена"},
            422: {"model": ErrorEnvelope, "description": "Неверный ID"},
        },
    )
    def read_record(id: int) -> Record:
        record = get_record(settings.db_path, id)
        if record is None:
            raise HTTPException(status_code=404)
        return record

    return app


app = create_app()
