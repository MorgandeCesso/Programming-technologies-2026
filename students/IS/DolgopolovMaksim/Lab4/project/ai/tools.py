import json
import sqlite3

from langchain.tools import tool
from vector_db.embedder import search

conn = sqlite3.connect("./db/itsm.db")
cursor = conn.cursor()

def search_embedder(query: str) -> list[dict]:
    return [
        {"source": hit["source"], "chunk": hit["chunk"], "text": hit["text"]}
        for hit in search(query, limit=3)
    ]

@tool
def search_knowledge_base(query: str) -> str:
    """
    Поиск по базе знаний.
    Возвращает список из 3 наиболее релевантных результатов в формате JSON.
    """
    hits = search_embedder(query)
    return json.dumps(hits, ensure_ascii=False)

@tool
def get_database_schema() -> str:
    """Возвращает схему таблиц базы данных в формате JSON."""
    with sqlite3.connect("./db/itsm.db") as conn:
        rows = conn.execute(
            """
            SELECT name, sql
            FROM sqlite_master
            WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """
        ).fetchall()
    schema = {name: definition for name, definition in rows}
    return json.dumps(schema, ensure_ascii=False)

@tool
def return_from_database(sql_query: str) -> str:
    """
    Выполняет произвольный SELECT и возвращает результат в формате JSON.
    Используй для JOIN-запросов, поиска пользователей (users), устройств (device_list), 
    заявок (requests), отделов (departments), категорий (category), приоритетов (priority),
    и статусов (status)
    """
    statement = sql_query.strip()
    if not statement.lower().startswith("select"):
        raise ValueError("Разрешён только запрос SELECT")

    with sqlite3.connect("./db/itsm.db") as conn:
        conn.row_factory = sqlite3.Row
        try:
            cursor = conn.execute(statement)
        except sqlite3.Error as exc:
            raise ValueError(f"Некорректный запрос SELECT: {exc}") from exc
        rows = cursor.fetchall()
        result = [dict(row) for row in rows]
    return json.dumps(result, ensure_ascii=False)

TOOLS = [search_knowledge_base, get_database_schema, return_from_database]