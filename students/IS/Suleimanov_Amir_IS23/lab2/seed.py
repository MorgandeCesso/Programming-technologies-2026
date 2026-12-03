from app.db.connection import get_connection

ROOMS = [
    ("RM-101", "Учебная аудитория 101"),
    ("RM-102", "Компьютерный класс 102"),
    ("RM-203", "Лаборатория 203"),
    ("RM-305", "Лекционная аудитория 305"),
    ("RM-410", "Кабинет 410"),
]


def seed_database():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS rooms (
                    id SERIAL PRIMARY KEY,
                    code VARCHAR(30) NOT NULL,
                    name VARCHAR(200) NOT NULL,
                    CONSTRAINT rooms_code_normalized
                        CHECK (code = UPPER(TRIM(code)))
                )
            """)

            cur.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS
                    rooms_code_unique
                ON rooms (UPPER(TRIM(code)))
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS observations (
                    id SERIAL PRIMARY KEY,
                    created_at TIMESTAMPTZ NOT NULL
                        DEFAULT CURRENT_TIMESTAMP,
                    original_text TEXT NOT NULL,
                    category VARCHAR(30) NOT NULL,
                    summary TEXT NOT NULL,
                    room_code VARCHAR(30),
                    observed_object TEXT,
                    condition_text TEXT,
                    details TEXT,
                    room_id INTEGER REFERENCES rooms(id),
                    match_status VARCHAR(20) NOT NULL
                        CHECK (match_status IN (
                            'matched',
                            'not_found',
                            'not_provided'
                        ))
                )
            """)

            for code, name in ROOMS:
                cur.execute("""
                    INSERT INTO rooms (code, name)
                    VALUES (%s, %s)
                    ON CONFLICT DO NOTHING
                """, (code, name))

    print("База данных готова.")
    print("Справочник помещений заполнен.")


if __name__ == "__main__":
    seed_database()
