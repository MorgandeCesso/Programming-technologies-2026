from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.ai import agent
from app.db.seed import init_db
from app.errors import AppError
from app.logic import indexing


class AskRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class ToolCall(BaseModel):
    name: str
    args: dict


class AskResponse(BaseModel):
    answer: str
    tools: list[ToolCall]


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    indexing.ensure_index()
    yield


app = FastAPI(title="NetDiag Agent", lifespan=lifespan)


@app.exception_handler(AppError)
async def app_error_handler(request: Request, error: AppError):
    return JSONResponse(status_code=error.status, content={"error": error.code, "message": error.message})


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/index")
def index() -> dict:
    return indexing.index_documents()


@app.post("/ask", response_model=AskResponse)
async def ask(body: AskRequest) -> dict:
    return await agent.ask(body.message.strip())
