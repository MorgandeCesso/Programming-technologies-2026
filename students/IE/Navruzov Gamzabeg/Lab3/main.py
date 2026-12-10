from fastapi import FastAPI

from api.routes import router

app = FastAPI(
    title="Lab 3 — Classic & Multimodal RAG (DocMind / АС «Учёт визитов»)",
    version="1.0.0",
)

app.include_router(router)
