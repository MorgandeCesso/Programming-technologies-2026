from pathlib import Path
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from config import COLLECTION_NAME, QDRANT_DIR


class QdrantRepository:
    def __init__(
        self,
        qdrant_dir: Path = QDRANT_DIR,
        collection_name: str = COLLECTION_NAME,
    ) -> None:
        self.qdrant_dir = qdrant_dir
        self.collection_name = collection_name

    def recreate_and_upsert(
        self,
        vectors: list[list[float]],
        payloads: list[dict[str, Any]],
    ) -> int:
        if not vectors:
            return 0

        self.qdrant_dir.mkdir(parents=True, exist_ok=True)
        client = QdrantClient(path=str(self.qdrant_dir))
        try:
            if client.collection_exists(self.collection_name):
                client.delete_collection(self.collection_name)

            client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=len(vectors[0]),
                    distance=Distance.COSINE,
                ),
            )

            points = [
                PointStruct(id=idx, vector=vec, payload=payload)
                for idx, (vec, payload) in enumerate(zip(vectors, payloads), start=1)
            ]
            client.upsert(collection_name=self.collection_name, points=points)
            return len(points)
        finally:
            client.close()

    def search(self, query_vector: list[float], limit: int = 3) -> list[dict[str, Any]]:
        if not self.qdrant_dir.exists():
            return []

        client = QdrantClient(path=str(self.qdrant_dir))
        try:
            if not client.collection_exists(self.collection_name):
                return []

            found = client.query_points(
                collection_name=self.collection_name,
                query=query_vector,
                limit=limit,
                with_payload=True,
            )
            return [
                {
                    "score": point.score,
                    "kind": point.payload.get("kind", "text"),
                    "source": point.payload.get("source"),
                    "chunk": point.payload.get("chunk"),
                    "text": point.payload.get("text", ""),
                    "storage_key": point.payload.get("storage_key"),
                }
                for point in found.points
            ]
        finally:
            client.close()
