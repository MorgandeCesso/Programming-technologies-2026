import json
from langchain.tools import tool
from src.vector_db.store import search

@tool
def search_documents(question: str) -> str:
    """Search the telemetry knowledge base for information needed to answer the user's question."""
    question = question.strip()
    if not question:
        return json.dumps({"error": "поисковый запрос пуст"}, ensure_ascii=False)
    return json.dumps(search(question, limit=3), ensure_ascii=False)
