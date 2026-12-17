import asyncio
import json
import logging

from openai import APIError

from ai.crag import evaluate_chunks, filter_chunks
from ai.llm_handler import generate
from ai.prompt import SYSTEM_PROMPT
from api.schemas import AnswerOut, GeneratedResult
from vector_db.embedder import search


logger = logging.getLogger(__name__)

search_lock = asyncio.Lock()

CATEGORIES = {
    "ROAD": "Дороги",
    "LIGHTING": "Освещение",
    "WASTE": "Отходы",
    "SNOW": "Уборка снега",
    "LANDSCAPING": "Благоустройство",
    "WATER": "Водоснабжение",
}


def manual_review(
    message,
    mode,
    reason,
    retrieved=None,
    sources=None,
):
    return AnswerOut(
        mode=mode,
        category_code=None,
        category=None,
        description=message,
        status="manual_review",
        requires_moderation=True,
        reason=reason,
        retrieved=retrieved or [],
        sources=sources or [],
    )


async def analyze_appeal(
    message: str,
    mode: str,
) -> AnswerOut:

    retrieved = []
    sources = []

    try:
        async with search_lock:
            retrieved = await asyncio.to_thread(
                search,
                message,
                3,
            )

    except Exception:
        logger.exception("Ошибка поиска в Qdrant")

        return manual_review(
            message,
            mode,
            "Векторная база недоступна",
        )

    sources = retrieved

    try:

        if mode == "crag":
            sources = []

            retrieved = await evaluate_chunks(
                message,
                retrieved,
            )

            sources = filter_chunks(retrieved)

        if not sources:

            return manual_review(
                message,
                mode,
                "Подходящие фрагменты не найдены",
                retrieved,
                sources,
            )

        context = "\n\n".join(
            f"Источник: {item['source']}\n"
            f"Фрагмент: {item['chunk']}\n"
            f"{item['text']}"
            for item in sources
        )

        prompt = json.dumps(
            {
                "appeal": message,
                "knowledge_base": context,
            },
            ensure_ascii=False,
        )

        result = await generate(
            SYSTEM_PROMPT,
            prompt,
            GeneratedResult,
        )

        code = result.category_code

        if code is None or code not in context:
            return manual_review(
                message,
                mode,
                "Категория не подтверждена базой знаний",
                retrieved,
                sources,
            )

        return AnswerOut(
            mode=mode,
            category_code=code,
            category=CATEGORIES[code],
            description=result.description,
            status="proposal",
            requires_moderation=True,
            retrieved=retrieved,
            sources=sources,
        )

    except (APIError, ValueError, RuntimeError):
        logger.exception("Ошибка интеллектуальной обработки")

        return manual_review(
            message,
            mode,
            "Не удалось выполнить обработку языковой моделью",
            retrieved,
            sources,
        )
