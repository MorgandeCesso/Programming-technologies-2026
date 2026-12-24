from fastembed import TextEmbedding
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from config import DOCS_DIR, QDRANT_PATH

COLLECTION_NAME = "doc_regulations"
EMBED_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

_client: QdrantClient | None = None
_embedder: TextEmbedding | None = None


def _get_client() -> QdrantClient:
    global _client
    if _client is None:
        QDRANT_PATH.mkdir(parents=True, exist_ok=True)
        _client = QdrantClient(path=str(QDRANT_PATH))
    return _client


def _get_embedder() -> TextEmbedding:
    global _embedder
    if _embedder is None:
        _embedder = TextEmbedding(model_name=EMBED_MODEL)
    return _embedder


def close_vector_store() -> None:
    global _client
    if _client is not None:
        _client.close()
        _client = None


def _chunk_markdown(text: str) -> list[str]:
    sections = [part.strip() for part in text.split("\n## ") if part.strip()]
    chunks: list[str] = []
    for idx, section in enumerate(sections):
        if idx > 0 and not section.startswith("#"):
            section = "## " + section
        chunks.append(section)
    return chunks


def index_documents() -> int:
    client = _get_client()
    if client.collection_exists(COLLECTION_NAME):
        count = client.count(COLLECTION_NAME).count
        if count > 0:
            return count

    embedder = _get_embedder()
    chunks: list[tuple[str, str]] = []

    for path in sorted(DOCS_DIR.glob("*.md")):
        content = path.read_text(encoding="utf-8")
        for chunk in _chunk_markdown(content):
            chunks.append((path.name, chunk))

    if not chunks:
        return 0

    texts = [text for _, text in chunks]
    vectors = [vec.tolist() for vec in embedder.embed(texts)]

    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=len(vectors[0]), distance=Distance.COSINE),
        )

    points = [
        PointStruct(
            id=idx,
            vector=vec,
            payload={"source": source, "text": text},
        )
        for idx, ((source, text), vec) in enumerate(zip(chunks, vectors), start=1)
    ]
    client.upsert(collection_name=COLLECTION_NAME, points=points)
    return len(points)


def search_docs(query: str, limit: int = 3) -> list[dict]:
    client = _get_client()
    embedder = _get_embedder()

    query_vec = next(embedder.embed([query])).tolist()
    response = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vec,
        limit=limit,
    )
    return [
        {
            "source": point.payload.get("source", ""),
            "score": round(point.score, 4),
            "text": point.payload.get("text", ""),
        }
        for point in response.points
    ]
