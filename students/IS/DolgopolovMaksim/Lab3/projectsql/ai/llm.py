import asyncio
import json
import os
import sqlite3
from contextlib import closing

from openai import AsyncOpenAI
from ai.prompt import SQL_PROMPT, SYSTEM_PROMPT
from config import BASE_URL, LLM_TIMEOUT, MODEL_NAME, API_KEY, DB_PATH
from vector_db.embedder import search

client = AsyncOpenAI(
    base_url=BASE_URL,
    api_key=API_KEY,
    timeout=LLM_TIMEOUT,
)

MAX_TOOL_ROUNDS = 3

TOOLS = [
    {
        "type": "function",
        "name": "search_knowledge_base",
        "description": (
            "Ищет фрагменты методических документов предприятия для поддержки "
            "пользователей и их обслуживания в случае возникновения инцидентов "
            "Вызывай только когда ответ зависит от этих документов."
        ),
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Короткий поисковый запрос по методическим документам предприятия",
                }
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "search_requests",
        "description": SQL_PROMPT,
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "sql_query": {
                    "type": "string",
                    "description": "Один SQL-запрос SELECT по схеме из инструкции инструмента",
                }
            },
            "required": ["sql_query"],
            "additionalProperties": False,
        },
    }
]


async def llm_response(message: str) -> str | list[dict[str, object]] | None:
    if not BASE_URL or not MODEL_NAME:
        raise RuntimeError("В .env нужны BASE_URL и MODEL_NAME")

    conversation: list = [{"role": "user", "content": message}]
    response = await client.responses.create(
        model=MODEL_NAME,
        instructions=SYSTEM_PROMPT,
        input=conversation,
        tools=TOOLS,
        tool_choice="auto",
        timeout=LLM_TIMEOUT,
    )

    for _ in range(MAX_TOOL_ROUNDS):
        calls = [item for item in response.output if item.type == "function_call"]
        if not calls:
            return response.output_text

        conversation.extend(response.output)
        requests_result = None
        for call in calls:
            tool_output = await call_tool(call.name, call.arguments)
            conversation.append(
                {
                    "type": "function_call_output",
                    "call_id": call.call_id,
                    "output": tool_output,
                }
            )
            if call.name == "search_requests":
                requests_result = json.loads(tool_output)
        if requests_result is not None:
            return requests_result

        response = await client.responses.create(
            model=MODEL_NAME,
            instructions=SYSTEM_PROMPT,
            input=conversation,
            tools=TOOLS,
            tool_choice="auto",
            timeout=LLM_TIMEOUT,
        )

    return response.output_text


async def call_tool(name: str, arguments: str | dict | None) -> str:
    if name == "search_knowledge_base":
        payload = parse_arguments(arguments)
        query = str(payload.get("query", "")).strip()
        if not query:
            return json.dumps({"error": "Пустой запрос"}, ensure_ascii=False)

        hits = await asyncio.to_thread(search_embedder, query)
        return json.dumps(hits, ensure_ascii=False)
    elif name == "search_requests":
        payload = parse_arguments(arguments)
        sql = payload.get("sql_query")
        if not isinstance(sql, str) or not sql.strip():
            raise ValueError("Для поиска заявок требуется SQL-запрос")
        return json.dumps(run_select(sql), ensure_ascii=False)
    raise ValueError(f"Неизвестный инструмент: {name}")


def search_embedder(query: str) -> list[dict]:
    return [
        {"source": hit["source"], "chunk": hit["chunk"], "text": hit["text"]}
        for hit in search(query, limit=3)
    ]


def parse_arguments(arguments: str | dict | None) -> dict:
    if isinstance(arguments, dict):
        return arguments
    if not arguments:
        return {}
    data = json.loads(arguments)
    if not isinstance(data, dict):
        raise ValueError("Аргументы функции должны быть объектом")
    return data


def run_select(sql: str) -> list[dict[str, object]]:
    statement = sql.strip()
    if not statement.lower().startswith("select"):
        raise ValueError("Разрешён только запрос SELECT")

    with closing(sqlite3.connect(f"{DB_PATH.as_uri()}?mode=ro", uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        try:
            cursor = conn.execute(statement)
        except sqlite3.Error as exc:
            raise ValueError(f"Некорректный запрос SELECT: {exc}") from exc
        expected_fields = {
            "id",
            "department",
            "request_code",
            "description",
            "category",
            "priority",
        }
        returned_fields = {column[0] for column in cursor.description}
        if returned_fields != expected_fields:
            raise ValueError("SELECT должен возвращать все поля заявки по заданной схеме")
        return [dict(row) for row in cursor.fetchall()]