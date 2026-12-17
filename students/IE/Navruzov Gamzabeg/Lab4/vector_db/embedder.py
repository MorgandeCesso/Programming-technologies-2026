import hashlib
import math
import re
from pathlib import Path
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from config import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    COLLECTION_NAME,
    DOCS_DIR,
    QDRANT_DIR,
    SEARCH_LIMIT,
    VECTOR_SIZE,
)

_TOKEN_RE = re.compile(r"[a-zа-яё0-9]+(?:-[a-zа-яё0-9]+)*", re.IGNORECASE)


def _signed_hash_index(feature: str, dim: int = VECTOR_SIZE) -> tuple[int, float]:
    digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
    raw = int.from_bytes(digest, "little", signed=False)
    idx = raw % dim
    sign = 1.0 if (raw >> 63) == 0 else -1.0
    return idx, sign


def embed_text(text: str, dim: int = VECTOR_SIZE) -> list[float]:
    """Строит L2-нормализованный вектор признаков (слова + символьные n-граммы) для Qdrant."""
    vec = [0.0] * dim
    tokens = _TOKEN_RE.findall(text.lower())
    if not tokens:
        return vec

    for tok in tokens:
        # Точный токен / код (например, dm-204, tpl-pas-01) имеет повышенный вес
        idx, sign = _signed_hash_index(f"w:{tok}", dim)
        vec[idx] += sign * 2.5

        # Символьные 3- и 4-граммы компенсируют морфологию русского языка
        padded = f"<{tok}>"
        for n in (3, 4):
            if len(padded) >= n:
                for i in range(len(padded) - n + 1):
                    gram = padded[i : i + n]
                    g_idx, g_sign = _signed_hash_index(f"g{n}:{gram}", dim)
                    vec[g_idx] += g_sign * 1.0

    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0.0:
        vec = [v / norm for v in vec]
    return vec


def _chunk_text(
    text: str,
    chunk_size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> list[str]:
    clean = text.strip()
    if not clean:
        return []

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", clean) if p.strip()]
    chunks: list[str] = []
    current = ""

    for para in paragraphs:
        if len(para) > chunk_size:
            if current:
                chunks.append(current)
                current = ""
            step = max(1, chunk_size - overlap)
            for start in range(0, len(para), step):
                part = para[start : start + chunk_size].strip()
                if part:
                    chunks.append(part)
            continue

        candidate = f"{current}\n\n{para}".strip() if current else para
        if len(candidate) <= chunk_size:
            current = candidate
        else:
            if current:
                chunks.append(current)
            tail = current[-overlap:].strip() if overlap > 0 and current else ""
            current = f"{tail}\n\n{para}".strip() if tail and len(tail) + len(para) + 2 <= chunk_size else para

    if current:
        chunks.append(current)
    return chunks


def index_documents(
    docs_dir: Path = DOCS_DIR,
    qdrant_dir: Path = QDRANT_DIR,
    collection_name: str = COLLECTION_NAME,
    force: bool = False,
) -> dict[str, int]:
    """Читает документы из docs_dir, нарезает на фрагменты и сохраняет векторы в Qdrant."""
    qdrant_dir.mkdir(parents=True, exist_ok=True)
    client = QdrantClient(path=str(qdrant_dir))
    try:
        if not force and client.collection_exists(collection_name):
            info = client.get_collection(collection_name)
            if (info.points_count or 0) > 0:
                return {"documents": 0, "chunks": int(info.points_count or 0), "skipped": 1}

        if client.collection_exists(collection_name):
            client.delete_collection(collection_name)

        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
        )

        points: list[PointStruct] = []
        doc_count = 0
        point_id = 1

        if docs_dir.exists():
            for path in sorted(docs_dir.iterdir()):
                if not path.is_file() or path.suffix.lower() not in {".md", ".txt"}:
                    continue
                content = path.read_text(encoding="utf-8")
                chunks = _chunk_text(content)
                if not chunks:
                    continue
                doc_count += 1
                for idx, chunk in enumerate(chunks, start=1):
                    points.append(
                        PointStruct(
                            id=point_id,
                            vector=embed_text(chunk),
                            payload={
                                "source": path.name,
                                "chunk": idx,
                                "text": chunk,
                            },
                        )
                    )
                    point_id += 1

        if points:
            client.upsert(collection_name=collection_name, points=points)

        return {"documents": doc_count, "chunks": len(points), "skipped": 0}
    finally:
        client.close()


def search(
    query: str,
    limit: int = SEARCH_LIMIT,
    qdrant_dir: Path = QDRANT_DIR,
    collection_name: str = COLLECTION_NAME,
) -> list[dict[str, Any]]:
    """Выполняет семантический поиск фрагментов документов в локальном Qdrant."""
    if not query.strip() or not qdrant_dir.exists():
        return []

    client = QdrantClient(path=str(qdrant_dir))
    try:
        if not client.collection_exists(collection_name):
            return []

        result = client.query_points(
            collection_name=collection_name,
            query=embed_text(query),
            limit=limit,
            with_payload=True,
        )
        return [
            {
                "score": round(float(pt.score), 4),
                "source": pt.payload.get("source"),
                "chunk": pt.payload.get("chunk"),
                "text": pt.payload.get("text", ""),
            }
            for pt in result.points
        ]
    finally:
        client.close()
