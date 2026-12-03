from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.controller import router
from app.ai.llm import ModelFailure
from app.services.observations import ObservationNotFound

app = FastAPI(title="Учёт результатов осмотра помещений", version="1.0")
app.include_router(router)


@app.exception_handler(RequestValidationError)
async def invalid_request(_request, _exc):
    return JSONResponse(status_code=422, content={
        "detail": {
            "code": "invalid_request",
            "message": "Проверьте параметры запроса. При создании передайте непустую строку message.",
        },
    })


@app.exception_handler(ModelFailure)
async def model_error(_request, exc: ModelFailure):
    return JSONResponse(status_code=exc.status, content={
        "detail": {"code": exc.code, "message": str(exc)},
    })


@app.exception_handler(ObservationNotFound)
async def observation_not_found(_request, _exc):
    return JSONResponse(status_code=404, content={
        "detail": {"code": "observation_not_found", "message": "Наблюдение не найдено."},
    })
