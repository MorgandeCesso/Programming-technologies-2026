import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from api.controller import router

@asynccontextmanager
async def lifespan(_: FastAPI):
    from db.seed import init_db
    from vector_db.embedder import index_documents
    init_db()
    count = await asyncio.to_thread(index_documents)
    print(f"В коллекции docs точек: {count}")
    yield

app = FastAPI(title="Workshop LangChain Assistant", lifespan=lifespan)
app.include_router(router)

@app.get("/health")
def health():
    return {"status": "ok"}
