from pathlib import Path
from threading import Lock
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
from sentence_transformers import SentenceTransformer
from vector_db.chunker import load_chunks

ROOT = Path(__file__).resolve().parent.parent
QDRANT_DIR = ROOT / "qdrant"
COLLECTION = "docs"
MODEL_NAME = "BAAI/bge-m3"
_model = None
_lock = Lock()

def _get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
    return _model

def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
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
    with _lock:
        vectors = embed_texts([chunk.text for chunk in chunks])
        client = QdrantClient(path=str(QDRANT_DIR))
        try:
            if client.collection_exists(COLLECTION):
                client.delete_collection(COLLECTION)
            client.create_collection(
                collection_name=COLLECTION,
                vectors_config=VectorParams(size=len(vectors[0]), distance=Distance.COSINE),
            )
            client.upsert(collection_name=COLLECTION, points=[
                PointStruct(id=index, vector=vector, payload={
                    "source": chunk.source, "chunk": chunk.number, "text": chunk.text,
                })
                for index, (chunk, vector) in enumerate(zip(chunks, vectors), start=1)
            ])
        finally:
            client.close()
    return len(chunks)

def search(query: str, limit: int = 3) -> list[dict]:
    with _lock:
        vector = embed_texts([query])[0]
        client = QdrantClient(path=str(QDRANT_DIR))
        try:
            if not client.collection_exists(COLLECTION):
                return []
            found = client.query_points(collection_name=COLLECTION, query=vector, limit=limit, with_payload=True)
        finally:
            client.close()
    return [dict(point.payload or {}) for point in found.points]

if __name__ == "__main__":
    print(f"{index_documents()} points -> {COLLECTION}")
