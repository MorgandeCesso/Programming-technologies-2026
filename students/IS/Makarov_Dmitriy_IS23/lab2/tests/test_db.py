import os

import psycopg
from dotenv import load_dotenv

load_dotenv()

try:
    with psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        connect_timeout=5
    ) as connection:

        with connection.cursor() as cursor:
            cursor.execute("SELECT version();")
            version = cursor.fetchone()[0]

            cursor.execute("SELECT current_database();")
            database = cursor.fetchone()[0]

            print("Подключение к PostgreSQL успешно!")
            print("Версия:", version)
            print("База данных:", database)

except psycopg.Error as error:
    print("Ошибка подключения к PostgreSQL:")
    print(error)