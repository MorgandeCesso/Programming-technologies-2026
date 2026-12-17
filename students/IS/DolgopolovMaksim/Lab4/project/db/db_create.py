import sqlite3

conn = sqlite3.connect("./db/itsm.db")
cursor = conn.cursor()


cursor.execute('''
    CREATE TABLE IF NOT EXISTS priority (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE
    );
''')

cursor.execute('''
    INSERT OR IGNORE INTO priority (name) VALUES
    ("Низкий"),
    ("Средний"),
    ("Высокий");
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS status (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE
    );
''')

cursor.execute('''
    INSERT OR IGNORE INTO status (name) VALUES
    ("new"),
    ("in_progress"),
    ("closed"),
    ("deleted");
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        description TEXT NOT NULL,
        assignedDepartmentId TEXT NOT NULL,
        request_code TEXT NOT NULL UNIQUE,
        categoryId TEXT NOT NULL,
        priorityId TEXT NOT NULL,
        statusId INTEGER NOT NULL,
        creatorId INTEGER NOT NULL,
        assigneeId INTEGER NOT NULL
    );
''')

cursor.execute("""
    CREATE TABLE IF NOT EXISTS departments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE
    );
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        departmentId INTEGER NOT NULL
    );
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS device_list (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        userId INTEGER NOT NULL,
        departmentId INTEGER NOT NULL,
        categoryId INTEGER NOT NULL,
        name TEXT NOT NULL,
        code TEXT NOT NULL UNIQUE
    );
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS category (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE
    );
""")

cursor.execute("""
    INSERT OR IGNORE INTO departments (id, name) VALUES
    (1, 'Бухгалтерия'),
    (2, 'IT-отдел'),
    (3, 'ППКС'),
    (4, 'Отдел кадров'),
    (5, 'Логистика');
""")

cursor.execute("""
    INSERT OR IGNORE INTO category (id, name) VALUES
    (1, 'Монитор'),
    (2, 'Клавиатура'),
    (3, 'Компьютерная мышь'),
    (4, 'Принтер'),
    (5, 'МФУ'),
    (6, 'ПК'),
    (7, 'Ноутбук'),
    (8, 'Веб-камера'),
    (9, 'Локальная сеть'),
    (10, 'ПО');
""")

cursor.execute("""
    INSERT OR IGNORE INTO users (id, username, departmentId) VALUES
    (1, 'ivanov', 1),
    (2, 'smirnova', 1),
    (3, 'petrov', 2),
    (4, 'sidorov', 2),
    (5, 'kuznecov', 3),
    (6, 'popov', 3),
    (7, 'sokolova', 3),
    (8, 'lebedeva', 4),
    (9, 'kozlov', 4),
    (10, 'novikov', 5);
""")

cursor.execute('''
    INSERT OR IGNORE INTO requests (description, assignedDepartmentId, request_code, categoryId, priorityId, statusId, creatorId, assigneeId) VALUES
    ("Сломался ноутбук, резко отключился и не включается", 1, "A-121", 7, 3, 3, 1, 5),
    ("Слегка гудит компьютер, что это и как поступать?", 1, "B-245", 6, 1, 3, 2, 6),
    ("Нет подключения к сети у компьютера", 1, "C-572", 9, 2, 2, 9, 6),
    ("Не работают клавиши стрелки на клавиатуре", 1, "D-895", 2, 1, 1, 10, 5),
    ("Монитор мигает", 1, "E-736", 1, 3, 3, 8, 7),
    ("Перестал работать Яндекс браузер", 2, "G-535", 10, 1, 2, 9, 3),
    ("Вылазит ошибка при открытии документа, сам документ при этом доступен", 2, "H-625", 10, 1, 1, 1, 4);
''')

cursor.execute("""
    INSERT OR IGNORE INTO device_list (userId, departmentId, categoryId, name, code) VALUES
    (1, 1, 6, 'Офисный ПК (i5/16GB)', 'WS-48291045'),
    (1, 1, 1, 'Dell P2422H', '73910482'),
    (1, 1, 2, 'Logitech K120', '19482736'),
    (1, 1, 3, 'Logitech B100', '84729103'),
    (1, 1, 8, 'Logitech C270', '39201847'),
    (1, 1, 4, 'HP LaserJet Pro M15w', '65102938'),
    (1, 1, 5, 'Kyocera Ecosys M2040dn', '91827364'),

    (2, 1, 7, 'HP ProBook 450 G8', 'WS-56473829'),
    (2, 1, 1, 'LG 24MK600M', '28374651'),
    (2, 1, 2, 'A4Tech KR-85', '64738291'),
    (2, 1, 3, 'A4Tech OP-620D', '10293847'),
    (2, 1, 8, 'Logitech C270', '75648392'),

    (3, 2, 6, 'Рабочая станция (Ryzen 5/16GB)', 'WS-90128374'),
    (3, 2, 1, 'Dell P2422H', '45612378'),
    (3, 2, 2, 'Logitech K120', '78945612'),
    (3, 2, 3, 'Logitech B100', '32165498'),
    (3, 2, 4, 'Brother HL-1110R', '65498732'),
    (3, 2, 5, 'HP LaserJet Pro M428fdw', '98732165'),

    (4, 2, 7, 'Lenovo ThinkPad E15', 'WS-14725836'),
    (4, 2, 1, 'Samsung S24R350', '25836914'),
    (4, 2, 2, 'Genius KB-110', '36914725'),
    (4, 2, 3, 'Genius DX-110', '74185296'),

    (5, 3, 6, 'Офисный ПК (i5/16GB)', 'WS-85296374'),
    (5, 3, 1, 'AOC 24B2XH', '96374185'),
    (5, 3, 2, 'Defender Element', '15935748'),
    (5, 3, 3, 'SmartBuy SBM-331', '35715948'),
    (5, 3, 4, 'Canon i-SENSYS LBP6030B', '75395148'),
    (5, 3, 5, 'Xerox B215', '95175348'),

    (6, 3, 6, 'Офисный ПК (i5/16GB)', 'WS-68421357'),
    (6, 3, 1, 'LG 24MK600M', '24681357'),
    (6, 3, 2, 'Logitech K120', '13572468'),
    (6, 3, 3, 'Logitech B100', '86429753'),

    (7, 4, 7, 'ASUS ExpertBook B1', 'WS-31415926'),
    (7, 4, 1, 'Dell P2422H', '53589793'),
    (7, 4, 2, 'A4Tech KR-85', '23846264'),
    (7, 4, 3, 'A4Tech OP-620D', '33832795'),
    (7, 4, 8, 'Logitech C920', '02884197'),
    (7, 4, 4, 'HP LaserJet Pro M15w', '16939937'),
    (7, 4, 5, 'Kyocera Ecosys M2040dn', '51058209'),

    (8, 4, 6, 'Офисный ПК (i5/16GB)', 'WS-74944592'),
    (8, 4, 1, 'Samsung S24R350', '30781640'),
    (8, 4, 2, 'Genius KB-110', '62862089'),
    (8, 4, 3, 'Genius DX-110', '98628034'),
    (8, 4, 8, 'A4Tech PK-910H', '82534211'),

    (9, 5, 6, 'Офисный ПК (i5/16GB)', 'WS-70679821'),
    (9, 5, 1, 'AOC 24B2XH', '48086513'),
    (9, 5, 2, 'Logitech K120', '28230664'),
    (9, 5, 3, 'Logitech B100', '70938446'),
    (9, 5, 4, 'Brother HL-1110R', '09550582'),
    (9, 5, 5, 'Xerox B215', '23172535'),

    (10, 5, 7, 'HP ProBook 450 G8', 'WS-94081284'),
    (10, 5, 1, 'LG 24MK600M', '81117450'),
    (10, 5, 2, 'Defender Element', '28410270'),
    (10, 5, 3, 'SmartBuy SBM-331', '19385211');
""")

conn.commit()
conn.close()