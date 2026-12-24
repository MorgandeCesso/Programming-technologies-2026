from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.controller import router
from db.seed import init_db
from vector_db.embedder import index_documents


@asynccontextmanager
async def lifespan(app):
    init_db()
    index_documents()
    yield


app = FastAPI(title="Тату-студия · Помощник администратора", lifespan=lifespan)
app.include_router(router)


@app.get("/health")
def health():
    return {"status": "ok"}
