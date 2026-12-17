from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from langgraph.errors import GraphRecursionError
from openai import APIConnectionError, APITimeoutError, APIStatusError
from src.api.schemas import AgentRequest, AgentResponse
from src.db.init_db import init_db
from src.services.agent import run_agent
from src.vector_db.store import index_documents

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    index_documents()
    yield

app = FastAPI(title="Интеллектуальный агент системы телеметрии", description="Анализ телеметрических данных с использованием LangChain", version="1.0.0", lifespan=lifespan)

@app.post("/agent", response_model=AgentResponse)
async def ask_agent(request: AgentRequest) -> AgentResponse:
    try:
        result = await run_agent(request.message)
        return AgentResponse(**result)
    except GraphRecursionError as exc:
        raise HTTPException(status_code=502, detail="превышен лимит шагов агента") from exc
    except APITimeoutError as exc:
        raise HTTPException(status_code=504, detail="превышено время ожидания модели") from exc
    except APIConnectionError as exc:
        raise HTTPException(status_code=503, detail="сервер языковой модели недоступен") from exc
    except APIStatusError as exc:
        raise HTTPException(status_code=502, detail="ошибка языковой модели") from exc
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
