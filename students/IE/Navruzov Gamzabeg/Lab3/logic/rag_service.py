import asyncio
import json
from typing import Any

from openai import AsyncOpenAI

from config import (
    ASSETS_DOCS_DIR,
    ASSETS_IMAGES_DIR,
    LM_STUDIO_API_KEY,
    LM_STUDIO_BASE_URL,
    LLM_MODEL,
    LLM_TIMEOUT,
    SEARCH_LIMIT,
)
from db.file_storage import LocalImageStorage
from db.qdrant_repo import QdrantRepository
from logic.chunker import Chunk, make_chunks, save_chunks_to_temp
from logic.embedder import embed_texts
from logic.parser import parse_document
from logic.vision import describe_image_bytes, describe_image_file

MAX_TOOL_ROUNDS = 3

SYSTEM_PROMPT = """Ты — технический ассистент ГИВЦ по АС «Учёт визитов» и модулю распознавания документов DocMind.
Ты НЕ знаешь заранее, какая информация лежит в базе знаний предприятия — узнать это можно ТОЛЬКО после вызова инструмента search_knowledge_base.
ОБЯЗАТЕЛЬНОЕ ПРАВИЛО: если в вопросе упоминаются ГИВЦ, ОАУЗ, АС «Учёт визитов», DocMind, сотрудники, должности, зарплаты, регламенты, шаблоны, схемы, экраны АРМ или коды ошибок — ты ОБЯЗАН сначала вызвать search_knowledge_base. Запрещено отвечать, что информации нет в базе знаний, не выполнив поиск.
Отвечай без вызова инструмента только на общие вопросы, не связанные с предприятием (приветствие, что такое Python и т.п.).
После получения результатов поиска отвечай строго на русском языке и только по найденным фрагментам. Если в найденных фрагментах нужных сведений нет, честно сообщи об этом."""

TOOLS = [
    {
        "type": "function",
        "name": "search_knowledge_base",
        "description": (
            "Поиск информации в локальной базе знаний ГИВЦ по АС «Учёт визитов» "
            "и модулю DocMind (регламенты, коды ошибок, архитектура, схемы, экраны АРМ)."
        ),
        "strict": False,
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Короткий поисковый запрос по базе знаний",
                }
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    }
]


class RagService:
    def __init__(
        self,
        repo: QdrantRepository,
        storage: LocalImageStorage,
    ) -> None:
        self.repo = repo
        self.storage = storage
        self.llm = AsyncOpenAI(
            base_url=LM_STUDIO_BASE_URL,
            api_key=LM_STUDIO_API_KEY,
            max_retries=0,
        )

    async def index_knowledge_base(self) -> dict[str, int]:
        all_chunks: list[Chunk] = []
        texts_to_embed: list[str] = []
        payloads: list[dict[str, Any]] = []

        # 1. Текстовые документы (.docx, .md, .txt)
        doc_count = 0
        if ASSETS_DOCS_DIR.exists():
            for path in sorted(ASSETS_DOCS_DIR.iterdir()):
                if path.suffix.lower() not in {".docx", ".md", ".txt"}:
                    continue
                parsed = parse_document(path)
                chunks = make_chunks(parsed)
                all_chunks.extend(chunks)
                doc_count += 1
                for ch in chunks:
                    texts_to_embed.append(ch.text)
                    payloads.append(
                        {
                            "kind": "text",
                            "source": ch.source.name,
                            "chunk": ch.number,
                            "text": ch.text,
                            "storage_key": None,
                        }
                    )

        save_chunks_to_temp(all_chunks)

        # 2. Изображения для мультимодального RAG (Vision-описание + сохранение в storage)
        image_count = 0
        if ASSETS_IMAGES_DIR.exists():
            for path in sorted(ASSETS_IMAGES_DIR.iterdir()):
                if path.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
                    continue
                storage_key = self.storage.save_image(path)
                description = await describe_image_file(path)
                texts_to_embed.append(description)
                payloads.append(
                    {
                        "kind": "image",
                        "source": path.name,
                        "chunk": 0,
                        "text": description,
                        "storage_key": storage_key,
                    }
                )
                image_count += 1

        vectors = embed_texts(texts_to_embed)
        total_points = self.repo.recreate_and_upsert(vectors, payloads)

        return {
            "documents_indexed": doc_count,
            "text_chunks": len(all_chunks),
            "images_indexed": image_count,
            "total_points": total_points,
        }

    def search(self, query: str, limit: int = SEARCH_LIMIT) -> list[dict[str, Any]]:
        vector = embed_texts([query])[0]
        return self.repo.search(vector, limit=limit)

    @staticmethod
    def _format_hits_for_llm(hits: list[dict[str, Any]]) -> str:
        # Оценку score модели не передаём — только источник, номер фрагмента, тип и текст
        cleaned = [
            {
                "kind": h["kind"],
                "source": h["source"],
                "chunk": h["chunk"],
                "text": h["text"],
            }
            for h in hits
        ]
        return json.dumps(cleaned, ensure_ascii=False)

    @staticmethod
    def _parse_arguments(raw_args: str | None) -> dict[str, Any]:
        if not raw_args:
            return {}
        try:
            parsed = json.loads(raw_args)
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            return {}

    async def ask_text(self, message: str) -> dict[str, Any]:
        conversation: list[Any] = [{"role": "user", "content": message}]
        used_rag = False
        collected_sources: list[dict[str, Any]] = []
        collected_images: list[str] = []

        response = await self.llm.responses.create(
            model=LLM_MODEL,
            instructions=SYSTEM_PROMPT,
            input=conversation,
            tools=TOOLS,
            tool_choice="auto",
            temperature=0.2,
            timeout=LLM_TIMEOUT,
        )

        for _ in range(MAX_TOOL_ROUNDS):
            calls = [item for item in response.output if item.type == "function_call"]
            if not calls:
                break

            conversation.extend(response.output)

            for call in calls:
                if call.name == "search_knowledge_base":
                    args = self._parse_arguments(call.arguments)
                    query = str(args.get("query", "")).strip() or message
                    hits = await asyncio.to_thread(self.search, query, SEARCH_LIMIT)
                    used_rag = True

                    for h in hits:
                        collected_sources.append(
                            {
                                "kind": h["kind"],
                                "source": h["source"],
                                "chunk": h["chunk"],
                                "score": round(float(h["score"]), 4),
                            }
                        )
                        if h["kind"] == "image" and h.get("storage_key"):
                            url = f"/storage/{h['storage_key']}"
                            if url not in collected_images:
                                collected_images.append(url)

                    tool_result = self._format_hits_for_llm(hits)
                else:
                    tool_result = json.dumps(
                        {"error": "Неизвестный инструмент"},
                        ensure_ascii=False,
                    )

                conversation.append(
                    {
                        "type": "function_call_output",
                        "call_id": call.call_id,
                        "output": tool_result,
                    }
                )

            response = await self.llm.responses.create(
                model=LLM_MODEL,
                instructions=SYSTEM_PROMPT,
                input=conversation,
                tools=TOOLS,
                tool_choice="auto",
                temperature=0.2,
                timeout=LLM_TIMEOUT,
            )

        return {
            "answer": (response.output_text or "").strip(),
            "used_rag": used_rag,
            "sources": collected_sources,
            "images": collected_images,
        }

    async def ask_with_image(
        self,
        image_bytes: bytes,
        mime_type: str,
        question: str,
    ) -> dict[str, Any]:
        # 1. Vision-модель описывает присланный пользователем скриншот/схему
        image_description = await describe_image_bytes(image_bytes, mime_type=mime_type)

        # 2. Ищем релевантные регламенты и похожие схемы по описанию + вопросу
        search_query = f"{question}\n{image_description}"
        hits = await asyncio.to_thread(self.search, search_query, SEARCH_LIMIT)

        context_json = self._format_hits_for_llm(hits)
        user_prompt = (
            f"Вопрос оператора: {question}\n\n"
            f"Описание прикреплённого изображения:\n{image_description}\n\n"
            f"Найденные фрагменты базы знаний:\n{context_json}\n\n"
            "Сопоставь изображение с найденной документацией и дай точный пошаговый ответ."
        )

        final_response = await self.llm.responses.create(
            model=LLM_MODEL,
            instructions=SYSTEM_PROMPT,
            input=user_prompt,
            temperature=0.2,
            timeout=LLM_TIMEOUT,
        )

        images = [
            f"/storage/{h['storage_key']}"
            for h in hits
            if h["kind"] == "image" and h.get("storage_key")
        ]

        return {
            "answer": (final_response.output_text or "").strip(),
            "image_description": image_description,
            "sources": [
                {
                    "kind": h["kind"],
                    "source": h["source"],
                    "chunk": h["chunk"],
                    "score": round(float(h["score"]), 4),
                }
                for h in hits
            ],
            "images": list(dict.fromkeys(images)),
        }
