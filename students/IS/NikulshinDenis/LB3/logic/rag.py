from config import TOP_K
from logic.embeddings import embed_query
from db.repository import search_chunks
from logic.llm import generate_answer


SYSTEM_PROMPT = """
Ты справочная система по оборудованию УРПТ.

Используй только факты из предоставленного контекста.
Не используй собственные знания.
Не расшифровывай сокращения, если их расшифровки
нет в контексте.

Выбери один из двух вариантов ответа:

1. Если контекст содержит ответ на вопрос,
дай краткий ответ на русском языке и укажи
название документа-источника.

2. Если контекст не содержит ответа,
напиши только:
Извините, у меня нет этой информации.

Отрицательный ответ является полноценным ответом,
если он подтверждается контекстом.

Нельзя одновременно давать ответ и писать
фразу об отсутствии информации.

Примеры:

Вопрос: Можно ли определить ресурс только по наработке?
Контекст: Ресурс нельзя определить только по наработке.
Ответ: Нет, одной наработки недостаточно.

Вопрос: Какова максимальная температура устройства?
Контекст: Устройство имеет аккумуляторную батарею.
Ответ: Извините, у меня нет этой информации.
"""


def ask_rag(question):
    query_vector = embed_query(question)

    chunks = search_chunks(
        query_vector,
        top_k=TOP_K
    )

    if not chunks:
        return {
            "answer": "Извините, у меня нет этой информации.",
            "sources": []
        }

    context = "\n\n".join(
        f"Источник: {row['filename']}\n"
        f"{row['content']}"
        for row in chunks
    )

    user_prompt = (
        f"Контекст:\n{context}\n\n"
        f"Вопрос: {question}"
    )

    answer = generate_answer(
        SYSTEM_PROMPT,
        user_prompt
    )

    return {
        "answer": answer,
        "sources": [
            {
                "filename": row["filename"],
                "chunk_index": row["chunk_index"],
                "similarity": round(
                    float(row["similarity"]), 4
                )
            }
            for row in chunks
        ]
    }