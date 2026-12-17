
from dataclasses import dataclass
from pathlib import Path
from threading import Lock

from docx import Document
from docx.oxml.text.paragraph import CT_P
from docx.oxml.table import CT_Tbl
from docx.text.paragraph import Paragraph
from docx.table import Table

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct
)

from app.config import (
    DOCS_DIR,
    TEMP_DIR,
    QDRANT_DIR,
    COLLECTION,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
    SEARCH_LIMIT
)

from app.db.embeddings import embed_texts, get_tokenizer


db_lock = Lock()


@dataclass
class Chunk:
    source: Path
    number: int
    text: str
    token_count: int
    path: Path


def read_document(path: Path) -> str:

    document = Document(path)

    blocks = []

    for element in document.element.body.iterchildren():


        if isinstance(element, CT_P):

            paragraph = Paragraph(
                element,
                document
            )

            text = paragraph.text.strip()

            if text:
                blocks.append(text)


        elif isinstance(element, CT_Tbl):

            table = Table(
                element,
                document
            )

            for row in table.rows:

                cells = [
                    cell.text.strip()
                    for cell in row.cells
                ]

                if any(cells):
                    blocks.append(" | ".join(cells))

    return "\n\n".join(blocks)



def split_text(
    text: str,
    size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP
):

    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError(
            "Некорректный размер чанка или перекрытия"
        )

    tokenizer = get_tokenizer()

    encoded = tokenizer(
        text,
        add_special_tokens=False,
        return_offsets_mapping=True,
        truncation=False
    )

    offsets = encoded["offset_mapping"]

    pieces = []

    step = size - overlap
    start = 0
    total = len(offsets)

    while start < total:

        end = min(start + size, total)

        char_start = offsets[start][0]
        char_end = offsets[end - 1][1]

        piece = text[char_start:char_end]

        pieces.append(
            (piece, end - start)
        )

        if end == total:
            break

        start += step

    return pieces



def make_chunks(document_path: Path) -> list[Chunk]:

    text = read_document(document_path)

    pieces = split_text(text)

    chunks = []

    for number, (piece, token_count) in enumerate(
        pieces,
        start=1
    ):

        filename = (
            f"{document_path.stem}_{number}.txt"
        )

        path = TEMP_DIR / filename

        path.write_text(
            piece,
            encoding="utf-8"
        )

        chunk = Chunk(
            source=document_path,
            number=number,
            text=piece,
            token_count=token_count,
            path=path
        )

        chunks.append(chunk)

        print(
            f"Создан чанк: {filename} | "
            f"{token_count} токенов"
        )

    return chunks



def fill_database(chunks: list[Chunk]):

    if not chunks:
        raise ValueError(
            "Нет чанков для индексирования"
        )

    texts = [
        chunk.path.read_text(encoding="utf-8")
        for chunk in chunks
    ]

    print("\nСоздание эмбеддингов...")

    vectors = embed_texts(texts)

    print(
        "Размерность вектора:",
        len(vectors[0])
    )

    print("Количество векторов:", len(vectors))

    with db_lock:

        client = QdrantClient(
            path=str(QDRANT_DIR)
        )

        try:


            if client.collection_exists(COLLECTION):

                client.delete_collection(
                    COLLECTION
                )

            client.create_collection(
                collection_name=COLLECTION,
                vectors_config=VectorParams(
                    size=len(vectors[0]),
                    distance=Distance.COSINE
                )
            )

            points = []

            for index, (chunk, vector, text) in enumerate(
                zip(chunks, vectors, texts),
                start=1
            ):

                point = PointStruct(
                    id=index,
                    vector=vector,
                    payload={
                        "source": chunk.source.name,
                        "chunk": chunk.number,
                        "text": text,
                        "token_count": chunk.token_count
                    }
                )

                points.append(point)

            client.upsert(
                collection_name=COLLECTION,
                points=points,
                wait=True
            )

            count = client.count(
                collection_name=COLLECTION,
                exact=True
            ).count

            print("\nБаза данных заполнена.")
            print("Коллекция:", COLLECTION)
            print("Количество точек:", count)

        finally:
            client.close()


def index_documents():

    documents = sorted(
        DOCS_DIR.glob("*.docx")
    )

    print(
        "Количество документов:",
        len(documents)
    )

    all_chunks = []

    for document in documents:

        print(
            f"\nОбработка: {document.name}"
        )

        chunks = make_chunks(document)

        all_chunks.extend(chunks)

    print(
        "\nОбщее количество чанков:",
        len(all_chunks)
    )

    fill_database(all_chunks)


def search(
    query: str,
    limit: int = SEARCH_LIMIT
) -> list[dict]:

    if not query.strip():
        raise ValueError(
            "Поисковый запрос не может быть пустым"
        )

    vector = embed_texts([query])[0]

    with db_lock:

        client = QdrantClient(
            path=str(QDRANT_DIR)
        )

        try:

            if not client.collection_exists(COLLECTION):
                raise RuntimeError(
                    "База знаний не проиндексирована"
                )

            found = client.query_points(
                collection_name=COLLECTION,
                query=vector,
                limit=limit,
                with_payload=True
            )

        finally:
            client.close()

    results = []

    for point in found.points:

        payload = point.payload or {}

        results.append({
            "score": point.score,
            "source": payload.get("source"),
            "chunk": payload.get("chunk"),
            "text": payload.get("text", ""),
            "token_count": payload.get("token_count")
        })

    return results


if __name__ == "__main__":
    index_documents()
