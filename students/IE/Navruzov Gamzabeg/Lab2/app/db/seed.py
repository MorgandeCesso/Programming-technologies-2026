from app.db.database import get_connection, init_db

INITIAL_EDITIONS = [
    ("Чистый код. Создание, анализ и рефакторинг", "Питер", "BK-118", "Профессиональная литература", "Разработчики"),
    ("Алгоритмы: построение и анализ", "Вильямс", "BK-204", "Учебное пособие", "Студенты и специалисты"),
    ("Проектирование высоконагруженных приложений", "Питер", "BK-305", "Техническая литература", "Взрослые"),
    ("Компьютерные сети", "Питер", "BK-412", "Учебник", "Студенты"),
    ("Искусственный интеллект: современный подход", "Диалектика", "BK-509", "Научная литература", "Специалисты"),
    ("Мастер и Маргарита", "АСТ", "BK-620", "Художественная литература", "Широкий круг читателей"),
]


def seed_editions() -> None:
    init_db()
    conn = get_connection()
    try:
        conn.executemany(
            """
            INSERT OR IGNORE INTO editions (name, publisher, book_code, type, target_audience)
            VALUES (?, ?, ?, ?, ?)
            """,
            INITIAL_EDITIONS,
        )
        conn.commit()
        print("Справочник editions успешно заполнен.")
    finally:
        conn.close()


if __name__ == "__main__":
    seed_editions()
