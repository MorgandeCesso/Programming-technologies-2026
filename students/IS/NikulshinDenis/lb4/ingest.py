from config import DOCS_DIR
from db.connection import get_connection
from logic.parser import parse_document
from logic.embeddings import split_text, embed_passages


def main():
    total_documents = 0
    total_chunks = 0

    paths = sorted(DOCS_DIR.glob("*.docx"))

    if not paths:
        raise RuntimeError("No Word documents found")

    with get_connection() as conn:
        with conn.cursor() as cur:

            for path in paths:
                text = parse_document(path)

                if not text:
                    continue

                chunks = split_text(text)
                embeddings = embed_passages(chunks)

                cur.execute(
                    """
                    INSERT INTO documents (filename, content)
                    VALUES (%s, %s)
                    ON CONFLICT (filename)
                    DO UPDATE SET content = EXCLUDED.content
                    RETURNING id
                    """,
                    (path.name, text)
                )

                document_id = cur.fetchone()[0]

                cur.execute(
                    """
                    DELETE FROM chunks
                    WHERE document_id = %s
                    """,
                    (document_id,)
                )

                for index, (chunk, vector) in enumerate(
                    zip(chunks, embeddings)
                ):
                    cur.execute(
                        """
                        INSERT INTO chunks
                        (document_id, chunk_index, content, embedding)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (document_id, index, chunk, vector)
                    )

                total_documents += 1
                total_chunks += len(chunks)

                print(f"{path.name}: {len(chunks)} chunks")

    print("\nImport completed")
    print(f"Documents: {total_documents}")
    print(f"Chunks: {total_chunks}")


if __name__ == "__main__":
    main()