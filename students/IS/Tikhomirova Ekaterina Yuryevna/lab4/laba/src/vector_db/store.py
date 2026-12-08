from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from src.config import QDRANT_DIR, COLLECTION, EMBEDDING_MODEL
from src.clients.embeddings import embed_text
from src.documents.loader import load_documents

def index_documents() -> int:
    documents = load_documents()
    points = []
    for number, document in enumerate(documents, start=1):
        vector = embed_text(document["text"])
        points.append(PointStruct(id=number, vector=vector, payload={"source": document["source"], "text": document["text"], "embedding_model": EMBEDDING_MODEL}))
    client = QdrantClient(path=str(QDRANT_DIR))
    try:
        if client.collection_exists(COLLECTION):
            client.delete_collection(COLLECTION)
        client.create_collection(collection_name=COLLECTION, vectors_config=VectorParams(size=len(points[0].vector), distance=Distance.COSINE))
        client.upsert(collection_name=COLLECTION, points=points, wait=True)
    finally:
        client.close()
    return len(points)

def search(query: str, limit: int = 3) -> list[dict]:
    vector = embed_text(query)
    client = QdrantClient(path=str(QDRANT_DIR))
    try:
        result = client.query_points(collection_name=COLLECTION, query=vector, limit=limit, with_payload=True)
        return [{"source": point.payload["source"], "text": point.payload["text"], "score": round(point.score, 4)} for point in result.points]
    finally:
        client.close()
