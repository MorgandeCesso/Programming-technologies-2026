from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.routes import router
from db.session import init_db
from vector_db.embedder import index_documents


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Инициализирует таблицы БД и индексирует документы в Qdrant до приёма запросов."""
    init_db()
    index_documents(force=False)
    yield


app = FastAPI(
    title="Lab 4 — LangChain / LangGraph Agent (DocMind / АС «Учёт визитов»)",
    description=(
        "Интеллектуальный агент сопровождения модуля распознавания документов DocMind "
        "с поиском по базе знаний в Qdrant, чтением таблиц SQLite/SQLAlchemy и расчётом SLA."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(router)
