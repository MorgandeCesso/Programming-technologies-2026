import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from app.config import Settings
from app.schemas import Extraction, MatchStatus, Record
from app.variant import PRODUCTS

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE CHECK (code = upper(trim(code)) AND code <> ''),
    name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    message TEXT NOT NULL,
    category TEXT NOT NULL CHECK (category IN ('quality', 'packaging', 'usability', 'other')),
    summary TEXT NOT NULL,
    product_code TEXT,
    rating_text TEXT,
    usage_period TEXT,
    details TEXT,
    product_id INTEGER REFERENCES products(id),
    match_status TEXT NOT NULL CHECK (
        (match_status = 'matched' AND product_id IS NOT NULL AND product_code IS NOT NULL)
        OR (match_status = 'not_found' AND product_id IS NULL AND product_code IS NOT NULL)
        OR (match_status = 'not_provided' AND product_id IS NULL AND product_code IS NULL)
    )
);
"""


def connect(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def normalize_code(code: str) -> str:
    return code.strip().upper()


def initialize(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect(path)) as connection, connection:
        connection.executescript(SCHEMA)
        connection.executemany(
            "INSERT INTO products (code, name) VALUES (?, ?) ON CONFLICT(code) DO NOTHING",
            ((normalize_code(code), name) for code, name in PRODUCTS),
        )


def save_record(path: Path, message: str, extracted: Extraction) -> Record:
    match_status: MatchStatus = "not_provided"
    product_id = None
    with closing(connect(path)) as connection, connection:
        if extracted.product_code is not None:
            product = connection.execute(
                "SELECT id FROM products WHERE code = ?",
                (normalize_code(extracted.product_code),),
            ).fetchone()
            match_status = "not_found"
            if product is not None:
                product_id = product["id"]
                match_status = "matched"

        created_at = datetime.now(timezone.utc)
        cursor = connection.execute(
            """INSERT INTO reviews (
                created_at, message, category, summary, product_code, rating_text,
                usage_period, details, product_id, match_status
            ) VALUES (
                :created_at, :message, :category, :summary, :product_code, :rating_text,
                :usage_period, :details, :product_id, :match_status
            )""",
            {
                **extracted.model_dump(),
                "created_at": created_at.isoformat(),
                "message": message,
                "product_id": product_id,
                "match_status": match_status,
            },
        )
        return Record(
            **extracted.model_dump(),
            id=cursor.lastrowid,
            created_at=created_at,
            message=message,
            product_id=product_id,
            match_status=match_status,
        )


def record_from_row(row: sqlite3.Row) -> Record:
    fields = dict(row)
    fields["created_at"] = datetime.fromisoformat(fields["created_at"])
    return Record.model_validate(fields)


def list_records(path: Path) -> list[Record]:
    with closing(connect(path)) as connection:
        return [record_from_row(row) for row in connection.execute("SELECT * FROM reviews ORDER BY id")]


def get_record(path: Path, record_id: int) -> Record | None:
    if not 1 <= record_id <= 2**63 - 1:
        return None
    with closing(connect(path)) as connection:
        row = connection.execute("SELECT * FROM reviews WHERE id = ?", (record_id,)).fetchone()
        return record_from_row(row) if row is not None else None


if __name__ == "__main__":
    settings = Settings.from_env()
    initialize(settings.db_path)
    print(f"Справочник заполнен: {settings.db_path}")
