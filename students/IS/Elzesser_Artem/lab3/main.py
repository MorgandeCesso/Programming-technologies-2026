import asyncio

from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.controller import router
from vector_db.embedder import warmup


@asynccontextmanager
async def lifespan(app: FastAPI):

    await asyncio.to_thread(warmup)

    yield


app = FastAPI(
    title="Лабораторная работа №3",
    description=(
        "Интеллектуальная обработка обращений граждан "
        "с использованием RAG и CRAG"
    ),
    version="1.0.0",
    lifespan=lifespan,
)


app.include_router(router)


@app.get("/health")
def health():

    return {
        "status": "ok",
    }