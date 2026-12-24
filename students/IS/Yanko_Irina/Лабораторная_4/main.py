import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse, JSONResponse

from api.controller import router


@asynccontextmanager
async def lifespan(_: FastAPI):
    from db.seed import init_db
    from vector_db.embedder import index_documents

    init_db()
    count = await asyncio.to_thread(index_documents)
    print(f"В коллекции docs точек: {count}")
    yield


app = FastAPI(
    title="ЛР №4. Помощник учебной библиотеки",
    docs_url=None,
    lifespan=lifespan,
)
app.include_router(router)


@app.get("/docs", include_in_schema=False)
def swagger_ui():
    page = get_swagger_ui_html(openapi_url=app.openapi_url, title=f"{app.title} — Swagger UI")
    # Скрываем только ссылку на схему в заголовке Swagger.
    style = "<style>.swagger-ui .info a[href='/openapi.json'], .swagger-ui .info .base-url {display:none}</style>"
    return HTMLResponse(page.body.decode().replace("</head>", style + "</head>"))


@app.get("/health")
def health():
    return {"status": "ok"}


@app.exception_handler(HTTPException)
async def http_error(_, exc: HTTPException):
    if isinstance(exc.detail, dict) and "code" in exc.detail:
        body = exc.detail
    else:
        body = {"code": "error", "detail": str(exc.detail)}
    return JSONResponse(status_code=exc.status_code, content=body)


@app.exception_handler(RequestValidationError)
async def validation_error(_, exc: RequestValidationError):
    parts = []
    for err in exc.errors():
        loc = ".".join(str(item) for item in err.get("loc", []) if item != "body")
        parts.append(f"{loc}: {err.get('msg')}" if loc else err.get("msg", ""))
    return JSONResponse(
        status_code=422,
        content={"code": "invalid_request", "detail": "; ".join(parts) or "Некорректное тело запроса"},
    )
