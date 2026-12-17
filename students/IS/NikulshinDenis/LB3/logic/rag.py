import json

from config import TOP_K
from logic.embeddings import embed_query
from db.repository import search_chunks
from logic.llm import request_model
from logic.crag import grade_chunks, filter_chunks


def search_knowledge_base(query):
    vector = embed_query(query)
    results = search_chunks(vector, top_k=TOP_K)

    return [
        {
            "filename": row["filename"],
            "chunk_index": row["chunk_index"],
            "content": row["content"],
            "similarity": round(
                float(row["similarity"]), 4
            )
        }
        for row in results
    ]


def unique_chunks(chunks):
    unique = {}

    for chunk in chunks:
        key = (
            chunk["filename"],
            chunk["chunk_index"]
        )

        if key not in unique:
            unique[key] = chunk

        elif chunk["similarity"] > unique[key]["similarity"]:
            unique[key] = chunk

    return list(unique.values())


def build_result(mode, answer, sources, evaluated_chunks):
    return {
        "mode": mode,
        "answer": answer,
        "sources": unique_chunks(sources),
        "evaluated_chunks": unique_chunks(evaluated_chunks)
    }


def debug_response(response):
    print("\n[DEBUG] Response status:")
    print(response.status)

    print("\n[DEBUG] Incomplete details:")
    print(response.incomplete_details)

    print("\n[DEBUG] Output text:")
    print(response.output_text)

    print("\n[DEBUG] Full response:")
    print(response.model_dump_json(indent=2))


def ask_rag(question, mode="rag"):
    if mode not in {"rag", "crag"}:
        raise ValueError("Invalid mode")

    conversation = [
        {
            "role": "user",
            "content": question
        }
    ]

    sources = []
    evaluated_chunks = []

    print(f"\n[Mode] {mode}")

    for _ in range(3):
        response = request_model(conversation)

        calls = [
            item
            for item in response.output
            if item.type == "function_call"
        ]

        if not calls:
            answer = response.output_text.strip()

            if not answer:
                debug_response(response)
                raise ValueError("Empty model response")

            return build_result(
                mode,
                answer,
                sources,
                evaluated_chunks
            )

        conversation.extend(
            item.model_dump(exclude_none=True)
            for item in response.output
        )

        for call in calls:
            if call.name != "search_knowledge_base":
                raise ValueError("Unknown tool")

            arguments = json.loads(call.arguments)

            query = arguments.get("query")

            if not isinstance(query, str) or not query.strip():
                raise ValueError("Invalid search query")

            print(f"[Function Calling] {call.name}")
            print(f"[Search query] {query}")

            results = search_knowledge_base(query)

            print(f"[Retrieved chunks] {len(results)}")

            if mode == "crag":
                graded = grade_chunks(question, results)

                evaluated_chunks.extend(graded)

                results = filter_chunks(graded)

                print(f"[Filtered chunks] {len(results)}")

            sources.extend(results)

            conversation.append(
                {
                    "type": "function_call_output",
                    "call_id": call.call_id,
                    "output": json.dumps(
                        results,
                        ensure_ascii=False
                    )
                }
            )

        if mode == "crag" and not sources:
            return build_result(
                mode,
                "В базе знаний отсутствует необходимая информация.",
                sources,
                evaluated_chunks
            )

    response = request_model(
        conversation,
        use_tools=False
    )

    answer = response.output_text.strip()

    if not answer:
        debug_response(response)
        raise ValueError("Empty model response")

    return build_result(
        mode,
        answer,
        sources,
        evaluated_chunks
    )