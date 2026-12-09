from psycopg.rows import dict_row
from db.connection import get_connection


def search_chunks(query_vector, top_k=3):
    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT
                    d.filename,
                    c.chunk_index,
                    c.content,
                    1 - (c.embedding <=> %s) AS similarity
                FROM chunks c
                JOIN documents d ON d.id = c.document_id
                ORDER BY c.embedding <=> %s
                LIMIT %s
                """,
                (query_vector, query_vector, top_k)
            )

            return cur.fetchall()