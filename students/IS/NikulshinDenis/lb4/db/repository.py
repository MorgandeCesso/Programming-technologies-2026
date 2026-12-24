from psycopg.rows import dict_row

from db.connection import get_connection

import re


def normalize_code(code):
    code = code.strip().upper()

    code = code.translate(str.maketrans({
        "A": "А",
        "K": "К",
        "B": "Б"
    }))

    match = re.fullmatch(
        r"(?:АКБ|АКВ)?\s*-?\s*([0-9]{1,3})",
        code
    )

    if match:
        number = int(match.group(1))
        return f"АКБ-{number:03d}"

    return code


def get_battery(code):
    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT *
                FROM batteries
                WHERE code = %s
                """,
                (normalize_code(code),)
            )

            return cur.fetchone()


def get_latest_measurement(code):
    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT m.*
                FROM measurements m
                JOIN batteries b ON b.id = m.battery_id
                WHERE b.code = %s
                ORDER BY m.measured_at DESC
                LIMIT 1
                """,
                (normalize_code(code),)
            )

            return cur.fetchone()


def get_measurements(code, limit=10):
    if not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100")

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT m.*
                FROM measurements m
                JOIN batteries b ON b.id = m.battery_id
                WHERE b.code = %s
                ORDER BY m.measured_at DESC
                LIMIT %s
                """,
                (normalize_code(code), limit)
            )

            return cur.fetchall()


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