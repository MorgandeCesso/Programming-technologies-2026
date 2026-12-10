from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from api.controller import router
from db.seed import init_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Лабораторная работа №2 — типография (вариант 1)",
    description="API регистрации предварительных заказов печати с локальной LLM.",
    lifespan=lifespan,
)
app.include_router(router)


@app.exception_handler(HTTPException)
async def http_error(_, exc: HTTPException):
    if isinstance(exc.detail, dict) and "code" in exc.detail:
        body = exc.detail
    else:
        body = {"code": "error", "detail": str(exc.detail)}
    return JSONResponse(status_code=exc.status_code, content=body)


@app.exception_handler(RequestValidationError)
async def validation_error(_, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"code": "invalid_request", "detail": "Некорректное поле message или тело запроса"},
    )


@app.exception_handler(Exception)
async def internal_error(_, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"code": "internal_error", "detail": "Внутренняя ошибка сервера"},
    )
