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

SYSTEM_PROMPT = """Ты — технический ассистент ГИВЦ по АС «Учёт визитов» и модулю распознавания документов DocMind.
Ты НЕ знаешь заранее, какая информация лежит в базе знаний предприятия — узнать это можно ТОЛЬКО после вызова инструмента search_knowledge_base.
ОБЯЗАТЕЛЬНОЕ ПРАВИЛО: если в вопросе упоминаются ГИВЦ, ОАУЗ, АС «Учёт визитов», DocMind, сотрудники, должности, зарплаты, регламенты, шаблоны, схемы, экраны АРМ или коды ошибок — ты ОБЯЗАН сначала вызвать search_knowledge_base. Запрещено отвечать, что информации нет в базе знаний, не выполнив поиск.
Отвечай без вызова инструмента только на общие вопросы, не связанные с предприятием (приветствие, что такое Python и т.п.).
После получения результатов поиска отвечай строго на русском языке и только по найденным фрагментам. Если в найденных фрагментах нужных сведений нет, честно сообщи об этом."""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_knowledge_base",
            "description": (
                "Поиск по базе знаний предприятия: регламенты, коды ошибок DocMind, "
                "шаблоны документов, архитектура, схемы и скриншоты АРМ."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Короткий поисковый запрос по сути вопроса пользователя.",
                    }
                },
                "required": ["query"],
            },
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

    async def ask_text(self, message: str) -> dict[str, Any]:
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": message},
        ]

        first_response = await self.llm.chat.completions.create(
            model=LLM_MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            temperature=0.2,
            timeout=LLM_TIMEOUT,
        )
        assistant_msg = first_response.choices[0].message

        if not assistant_msg.tool_calls:
            return {
                "answer": (assistant_msg.content or "").strip(),
                "used_rag": False,
                "sources": [],
                "images": [],
            }

        # Сохраняем вызов инструмента в историю диалога
        messages.append(
            {
                "role": "assistant",
                "content": assistant_msg.content or "",
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in assistant_msg.tool_calls
                ],
            }
        )

        collected_sources: list[dict[str, Any]] = []
        collected_images: list[str] = []

        for tc in assistant_msg.tool_calls:
            if tc.function.name == "search_knowledge_base":
                args = json.loads(tc.function.arguments or "{}")
                query = args.get("query", message)
                hits = self.search(query=query, limit=SEARCH_LIMIT)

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
                tool_result = json.dumps({"error": "Неизвестный инструмент"}, ensure_ascii=False)

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": tool_result,
                }
            )

        final_response = await self.llm.chat.completions.create(
            model=LLM_MODEL,
            messages=messages,
            temperature=0.2,
            timeout=LLM_TIMEOUT,
        )
        answer = (final_response.choices[0].message.content or "").strip()

        return {
            "answer": answer,
            "used_rag": True,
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
        hits = self.search(query=search_query, limit=SEARCH_LIMIT)

        context_json = self._format_hits_for_llm(hits)
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"Вопрос оператора: {question}\n\n"
                    f"Описание прикреплённого изображения:\n{image_description}\n\n"
                    f"Найденные фрагменты базы знаний:\n{context_json}\n\n"
                    "Сопоставь изображение с найденной документацией и дай точный пошаговый ответ."
                ),
            },
        ]

        final_response = await self.llm.chat.completions.create(
            model=LLM_MODEL,
            messages=messages,
            temperature=0.2,
            timeout=LLM_TIMEOUT,
        )

        images = [
            f"/storage/{h['storage_key']}"
            for h in hits
            if h["kind"] == "image" and h.get("storage_key")
        ]

        return {
            "answer": (final_response.choices[0].message.content or "").strip(),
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
