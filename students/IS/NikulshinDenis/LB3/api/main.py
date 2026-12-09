import logging

from fastapi import FastAPI, HTTPException

from api.schemas import (
    QuestionRequest,
    RAGResponse,
    SQLResponse
)

from logic.rag import ask_rag
from logic.text_to_sql import ask_sql


logger = logging.getLogger(__name__)


app = FastAPI(
    title="URPT RAG System",
    description=(
        "Интеллектуальная система поиска "
        "и анализа данных оборудования УРПТ"
    ),
    version="1.0.0"
)


@app.get("/health", tags=["System"])
def health():
    return {"status": "ok"}


@app.post(
    "/rag",
    response_model=RAGResponse,
    tags=["Classical RAG"]
)
def rag_endpoint(request: QuestionRequest):
    try:
        return ask_rag(request.question)

    except Exception:
        logger.exception("RAG error")

        raise HTTPException(
            status_code=500,
            detail="Ошибка обработки RAG-запроса"
        )


@app.post(
    "/text-to-sql",
    response_model=SQLResponse,
    tags=["Text-to-SQL"]
)
def sql_endpoint(request: QuestionRequest):
    try:
        return ask_sql(request.question)

    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="SQL-запрос отклонён"
        )

    except Exception:
        logger.exception("Text-to-SQL error")

        raise HTTPException(
            status_code=500,
            detail="Ошибка обработки SQL-запроса"
        )
