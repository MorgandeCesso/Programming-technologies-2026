import sqlite3
from config import DB_PATH


conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()


cursor.execute('''
    CREATE TABLE IF NOT EXISTS requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        description TEXT NOT NULL,
        assigned_department TEXT NOT NULL,
        request_code TEXT NOT NULL UNIQUE,
        category TEXT NOT NULL,
        priority TEXT NOT NULL
    );
''')


cursor.execute('''
    INSERT OR IGNORE INTO requests (description, assigned_department, request_code, category, priority) VALUES
    ("Сломался компьютер, резко отключился и не включается", "ППКС", "A-121", "АРМ", "Высокий"),
    ("Слегка гудит компьютер, что это и как поступать?", "ППКС", "B-245", "АРМ", "Низкий"),
    ("Нет подключения к сети у компьютера", "MES-системы", "C-572", "Локальная сеть", "Высокий"),
    ("Не работают клавиши стрелки на клавиатуре", "ППКС", "D-895", "Периферия", "Низкий"),
    ("Монитор мигает", "ППКС", "E-736", "Периферия", "Высокий")
''')


conn.commit()
conn.close()