import asyncio
from openai import AsyncOpenAI
from ai.prompt import SYSTEM_PROMPT, GRADING_PROMPT
from config import BASE_URL, LLM_TIMEOUT, MODEL_NAME, MODEL_TOKEN

client = AsyncOpenAI(
    base_url=BASE_URL,
    api_key=MODEL_TOKEN or "not-set",
    timeout=LLM_TIMEOUT,
)

async def llm_response(message: str, mode: str = "classic") -> str:
    if not BASE_URL or not MODEL_NAME:
        raise RuntimeError("в .env нужны BASE_URL и MODEL_NAME")

    hits = await asyncio.to_thread(_search, message)
    print(f"[RAG] режим: {mode}; найдено фрагментов: {len(hits)}", flush=True)

    if mode == "crag":
        hits = await _grade_hits(message, hits)
        print(f"[CRAG] фрагментов после проверки: {len(hits)}", flush=True)

    if not hits:
        return "в документах учебной библиотеки не найдены сведения для ответа на этот вопрос."

    context = "\n\n".join(
        f"источник: {hit['source']}; фрагмент: {hit['chunk']}; "
        f"оценка: {hit.get('grade', 'не требуется')}\n{hit['text']}"
        for hit in hits
    )
    response = await client.responses.create(
        model=MODEL_NAME,
        instructions=SYSTEM_PROMPT,
        input=f"вопрос читателя: {message}\n\nфрагменты документов:\n{context}",
        timeout=LLM_TIMEOUT,
    )
    return response.output_text or ""


def _search(query: str) -> list[dict]:
    from vector_db.embedder import search

    return [
        {"source": hit["source"], "chunk": hit["chunk"], "text": hit["text"]}
        for hit in search(query, limit=3)
    ]

async def _grade_hits(question: str, hits: list[dict]) -> list[dict]:
    result = []

    for hit in hits:
        response = await client.responses.create(
            model=MODEL_NAME,
            instructions=GRADING_PROMPT,
            input=f"вопрос: {question}\n\nфрагмент: {hit['text']}",
            timeout=LLM_TIMEOUT,
        )

        grade = response.output_text.strip().lower()

        if grade not in ("подходит", "сомнительно", "не подходит"):
            raise ValueError("некорректная оценка фрагмента")

        if grade != "не подходит":
            result.append({**hit, "grade": grade})

    return result