from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from langgraph.errors import GraphRecursionError
from pydantic import BaseModel, Field

from ai.graph import extract_final_text, extract_used_tools, get_agent
from db.session import init_db
from vector_db.store import close_vector_store, index_documents


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    index_documents()
    yield
    close_vector_store()


app = FastAPI(
    title="DocMind Agent API (АС «Учёт визитов»)",
    version="1.0.0",
    lifespan=lifespan,
)


class ChatRequest(BaseModel):
    message: str = Field(
        ...,
        min_length=1,
        examples=[
            "Проверь документ DOC-203: можно ли экспортировать его в АС «Учёт визитов»?"
        ],
    )


class ChatResponse(BaseModel):
    answer: str
    tools_used: list[str]


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        result = await get_agent().ainvoke(
            {"messages": [{"role": "user", "content": request.message}]},
            config={"recursion_limit": 15},
        )
    except GraphRecursionError as exc:
        raise HTTPException(
            status_code=502,
            detail="Агент превысил лимит шагов (зациклился на вызовах инструментов).",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Ошибка при обращении к LLM-серверу: {exc}",
        ) from exc

    messages = result.get("messages", [])
    answer = extract_final_text(messages)
    if not answer:
        raise HTTPException(status_code=502, detail="Модель вернула пустой ответ.")

    return ChatResponse(
        answer=answer,
        tools_used=extract_used_tools(messages),
    )
