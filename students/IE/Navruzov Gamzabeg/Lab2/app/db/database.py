import sqlite3
from typing import Optional

from app.config import settings
from app.schemas import ExtractedData, StatusType


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(settings.database_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    conn = get_connection()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS editions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                publisher TEXT NOT NULL,
                book_code TEXT NOT NULL UNIQUE,
                type TEXT NOT NULL,
                target_audience TEXT NOT NULL
            );
        """)
        conn.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS editions_book_code_normalized
            ON editions (UPPER(TRIM(book_code)));
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                input_text TEXT NOT NULL,
                category TEXT NOT NULL,
                summary TEXT NOT NULL,
                book_code TEXT,
                reader_card TEXT,
                requested_period TEXT,
                result_status TEXT NOT NULL,
                edition_id INTEGER REFERENCES editions(id),
                details TEXT,
                CHECK (result_status IN ('matched', 'not_found', 'not_provided'))
            );
        """)
        conn.commit()
    finally:
        conn.close()


def find_edition_id(book_code: str) -> Optional[int]:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT id FROM editions WHERE UPPER(TRIM(book_code)) = ?",
            (book_code.strip().upper(),),
        ).fetchone()
        return row["id"] if row else None
    finally:
        conn.close()


def save_request(
    *,
    created_at: str,
    input_text: str,
    extracted: ExtractedData,
    edition_id: Optional[int],
    result_status: StatusType,
) -> dict:
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO requests (
                date, input_text, category, summary, book_code,
                reader_card, requested_period, result_status, edition_id, details
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                created_at,
                input_text,
                extracted.category,
                extracted.summary,
                extracted.book_code,
                extracted.reader_card,
                extracted.requested_period,
                result_status,
                edition_id,
                extracted.details,
            ),
        )
        new_id = cursor.lastrowid
        conn.commit()
        row = conn.execute("SELECT * FROM requests WHERE id = ?", (new_id,)).fetchone()
        return dict(row)
    finally:
        conn.close()


def get_all_requests() -> list[dict]:
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM requests ORDER BY id DESC").fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_request_by_id(request_id: int) -> Optional[dict]:
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM requests WHERE id = ?", (request_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()
