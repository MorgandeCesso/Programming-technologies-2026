from contextlib import contextmanager

from app.db.connection import get_connection


@contextmanager
def transaction():
    with get_connection() as conn:
        yield conn


def find_room_id(conn, code: str) -> int | None:
    room = conn.execute(
        "SELECT id FROM rooms WHERE UPPER(TRIM(code)) = UPPER(TRIM(%s))",
        (code,),
    ).fetchone()
    return room["id"] if room else None


def insert_observation(conn, values: dict) -> dict:
    return conn.execute("""
        INSERT INTO observations (
            original_text, category, summary, room_code, observed_object,
            condition_text, details, room_id, match_status
        )
        VALUES (
            %(original_text)s, %(category)s, %(summary)s, %(room_code)s,
            %(observed_object)s, %(condition_text)s, %(details)s, %(room_id)s,
            %(match_status)s
        )
        RETURNING *
    """, values).fetchone()


def list_observations() -> list[dict]:
    with get_connection() as conn:
        return conn.execute("SELECT * FROM observations ORDER BY id").fetchall()


def find_observation(observation_id: int) -> dict | None:
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM observations WHERE id = %s", (observation_id,),
        ).fetchone()
