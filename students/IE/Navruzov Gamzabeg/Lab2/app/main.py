from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.db.database import init_db
from app.routers.requests import router as requests_router
from app.schemas import ErrorOut

ERROR_CODES = {
    404: "NOT_FOUND",
    502: "LLM_INVALID_RESPONSE",
    503: "LLM_UNAVAILABLE",
    504: "LLM_TIMEOUT",
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Library Requests API",
    description="API-сервис структурирования читательских запросов через Responses API",
    version="2.0.0",
    lifespan=lifespan,
)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=ErrorOut(
            error_code="VALIDATION_ERROR",
            detail="Поле 'message' отсутствует, имеет неверный тип или содержит только пробелы.",
        ).model_dump(),
    )


@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorOut(
            error_code=ERROR_CODES.get(exc.status_code, "HTTP_ERROR"),
            detail=str(exc.detail),
        ).model_dump(),
    )


app.include_router(requests_router)
