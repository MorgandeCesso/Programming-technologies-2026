from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.routes import router


app = FastAPI(
    title="API типографии",
    description=(
        "Сервис структурирования предварительных "
        "заказов на печать с использованием локальной LLM"
    ),
    version="1.0.0"
)


@app.exception_handler(HTTPException)
async def http_error_handler(
    request: Request,
    error: HTTPException
):
    return JSONResponse(
        status_code=error.status_code,
        content={"error": error.detail},
        headers=error.headers
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request,
    error: RequestValidationError
):
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "validation_error",
                "message": (
                    "Поле message должно содержать "
                    "непустую строку"
                )
            }
        }
    )


app.include_router(router)