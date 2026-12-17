import json
import time

from app.config import MODEL_NAME, SEARCH_LIMIT
from app.logic.llm import client
from app.logic.prompts import SYSTEM_PROMPT
from app.db.knowledge_db import search
from app.logic.crag import grade_documents


TOOLS = [
    {
        "type": "function",
        "name": "search_knowledge_base",
        "description": (
            "Поиск информации во внутренних "
            "документах типографии ПринтЛаб"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": (
                        "Краткий поисковый запрос"
                    )
                }
            },
            "required": ["query"],
            "additionalProperties": False
        }
    }
]


def search_knowledge_base(
    query: str,
    question: str,
    mode: str
):

    documents = search(
        query,
        limit=SEARCH_LIMIT
    )

    if mode == "crag":

        documents = grade_documents(
            question,
            documents
        )

        has_relevant = any(
            document["relevance"] == "relevant"
            for document in documents
        )

        for document in documents:

            document["included_in_context"] = (
                has_relevant
                and document["relevance"]
                in ("relevant", "uncertain")
            )

    else:

        for document in documents:
            document["included_in_context"] = True

    return documents


def ask(
    question: str,
    mode: str = "rag"
) -> dict:

    start = time.perf_counter()

    if mode not in ("rag", "crag"):
        raise ValueError("Неизвестный режим RAG")

    conversation = [
        {
            "role": "user",
            "content": question + "\n/no_think"
        }
    ]

    sources = []
    tool_called = False


    response = client.responses.create(
        model=MODEL_NAME,
        instructions=SYSTEM_PROMPT,
        input=conversation,
        tools=TOOLS,
        tool_choice="auto",
        temperature=0.2,
        max_output_tokens=8124
    )

    if response.status == "incomplete":
        raise ValueError(
            "Получен неполный ответ модели"
        )

    tool_calls = [
        item for item in response.output
        if item.type == "function_call"
    ]

    if tool_calls:

        tool_called = True


        conversation.extend(response.output)

        for tool_call in tool_calls:

            if tool_call.name != "search_knowledge_base":
                raise ValueError(
                    "Неизвестный инструмент"
                )

            arguments = json.loads(
                tool_call.arguments
            )

            query = arguments.get("query")

            if (
                not isinstance(query, str)
                or not query.strip()
            ):
                raise ValueError(
                    "Некорректный поисковый запрос"
                )

            print("\nВызван инструмент:")
            print(tool_call.name)
            print("Поисковый запрос:", query)

            documents = search_knowledge_base(
                query=query,
                question=question,
                mode=mode
            )

            sources.extend(documents)


            context = []

            for document in documents:

                if not document["included_in_context"]:
                    continue

                fragment = {
                    "source": document["source"],
                    "chunk": document["chunk"],
                    "text": document["text"]
                }

                if mode == "crag":
                    fragment["relevance"] = (
                        document["relevance"]
                    )

                context.append(fragment)

            tool_result = {
                "documents": context
            }

            if not context:
                tool_result["message"] = (
                    "Достаточной информации "
                    "в документах нет"
                )


            conversation.append({
                "type": "function_call_output",
                "call_id": tool_call.call_id,
                "output": json.dumps(
                    tool_result,
                    ensure_ascii=False
                )
            })


        if (
            mode == "crag"
            and not any(
                source["relevance"] == "relevant"
                for source in sources
            )
        ):

            answer = (
                "В документах типографии «ПринтЛаб» "
                "недостаточно информации для ответа "
                "на данный вопрос."
            )

        else:


            final_response = client.responses.create(
                model=MODEL_NAME,
                instructions=SYSTEM_PROMPT,
                input=conversation,
                tools=TOOLS,
                tool_choice="none",
                temperature=0.2,
                max_output_tokens=1024
            )

            if final_response.status == "incomplete":
                raise ValueError(
                    "Получен неполный итоговый ответ"
                )

            answer = final_response.output_text

    else:


        answer = response.output_text

    if not answer or not answer.strip():
        raise ValueError(
            "Модель не сформировала текстовый ответ"
        )

    elapsed = time.perf_counter() - start
    source_info = []

    for document in sources:

        source_info.append({
            "source": document["source"],
            "chunk": document["chunk"],
            "score": round(document["score"], 4),
            "relevance": document.get("relevance"),
            "reason": document.get("reason"),
            "included_in_context": document[
                "included_in_context"
            ]
        })

    return {
        "answer": answer,
        "mode": mode,
        "tool_called": tool_called,
        "sources": source_info,
        "elapsed_seconds": round(elapsed, 3)
    }
