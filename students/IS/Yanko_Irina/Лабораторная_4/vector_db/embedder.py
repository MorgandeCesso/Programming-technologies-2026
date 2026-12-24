import sys
import os
import re
import zlib
from threading import RLock
from pathlib import Path

if __name__ == "__main__" and __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
from vector_db.chunker import CHUNK_SIZE, load_chunks

_lock = RLock()

ROOT = Path(__file__).resolve().parent.parent
QDRANT_DIR = ROOT / "qdrant"
COLLECTION = "docs"
MODEL_NAME = "BAAI/bge-m3"

_model = None


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    if os.getenv("EMBEDDER", "local") == "local":
        return [_local_vector(text) for text in texts]
    vectors = _get_model().encode(
        texts,
        batch_size=4,
        normalize_embeddings=True,
        show_progress_bar=False,
        convert_to_numpy=True,
    )
    return [vector.tolist() for vector in vectors]


def index_documents() -> int:
    chunks = load_chunks()
    if not chunks:
        raise RuntimeError("В docs нет текстовых документов")

    vectors = embed_texts([chunk.text for chunk in chunks])
    client = QdrantClient(path=str(QDRANT_DIR))
    try:
        if client.collection_exists(COLLECTION):
            client.delete_collection(COLLECTION)
        client.create_collection(
            collection_name=COLLECTION,
            vectors_config=VectorParams(size=len(vectors[0]), distance=Distance.COSINE),
        )
        client.upsert(
            collection_name=COLLECTION,
            points=[
                PointStruct(
                    id=index,
                    vector=vector,
                    payload={
                        "source": chunk.source,
                        "chunk": chunk.number,
                        "text": chunk.text,
                    },
                )
                for index, (chunk, vector) in enumerate(zip(chunks, vectors), start=1)
            ],
        )
    finally:
        client.close()
    return len(chunks)


def search(query: str, limit: int = 3) -> list[dict]:
    # Локальный Qdrant допускает только одно открытие каталога за раз.
    with _lock:
        return _search(query, limit)


def _search(query: str, limit: int) -> list[dict]:
    vector = embed_texts([query])[0]
    client = QdrantClient(path=str(QDRANT_DIR))
    try:
        if not client.collection_exists(COLLECTION):
            return []
        found = client.query_points(
            collection_name=COLLECTION,
            query=vector,
            limit=limit,
            with_payload=True,
        )
    finally:
        client.close()
    return [
        {
            "source": point.payload.get("source"),
            "chunk": point.payload.get("chunk"),
            "text": point.payload.get("text", ""),
        }
        for point in found.points
    ]


# Для небольшого корпуса считаем общие части слов без скачивания весов.
def _local_vector(text: str) -> list[float]:
    vector = [0.0] * 4096
    for word in re.findall(r"[а-яa-z0-9]+", text.lower().replace("ё", "е")):
        if len(word) < 3:
            continue
        for i in range(len(word) - 2):
            key = zlib.crc32(word[i:i+3].encode()) % len(vector)
            vector[key] += 1.0
    return vector


def _get_model():
    from sentence_transformers import SentenceTransformer
    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
    return _model


if __name__ == "__main__":
    count = index_documents()
    print(f"{count} points -> {COLLECTION}, chunk size {CHUNK_SIZE}")
