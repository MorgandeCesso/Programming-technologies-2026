
import json

from logic.llm import generate_answer
from db.sql_repository import execute_sql


SQL_PROMPT = """
Ты генератор SQL-запросов для PostgreSQL.

Преобразуй вопрос пользователя в один SELECT-запрос.

Структура базы данных:

devices:
- id: идентификатор устройства
- device_type: тип устройства

snapshots:
- id: идентификатор снимка
- device_id: ссылка на devices.id
- measured_at: дата диагностики
- operating_hours: общая наработка в часах
- uptime_hours: время работы после запуска
- bcc_state: состояние опроса BCC
- bat_error: признак ошибки АКБ
- on_battery: питание от аккумулятора
- bat_low: признак низкого заряда

latest_snapshots:
Содержит те же поля, что и snapshots,
но только последний снимок каждого устройства.

register_values:
- snapshot_id: ссылка на snapshots.id
- address: адрес регистра
- name: название регистра
- raw_value: значение регистра

Правила:

1. Для вопросов о последнем известном состоянии
устройств используй latest_snapshots.

2. Для подсчёта всех исторических снимков
используй snapshots.

3. Для подсчёта устройств используй devices.

4. Диагностические признаки:
   bat_error = 1 — установлен признак BatError.
   on_battery = 1 — питание от аккумулятора.
   bat_low = 1 — установлен признак низкого заряда.
   bcc_state = 1 — опрос BCC включён.

5. Значение 0 означает отсутствие признака.
NULL означает отсутствие данных.
Не используй IS NOT NULL вместо проверки = 1.

6. Не путай bat_error, on_battery и bat_low.

7. Не используй оконные функции и CTE.
Для последних снимков уже существует
представление latest_snapshots.

8. Разрешены функции COUNT, SUM, AVG, MIN,
MAX, ROUND и COALESCE.

9. Используй только указанные таблицы и поля.

10. Разрешён только SELECT.
Если пользователь просит изменить или удалить
данные, верни NO_SQL.

11. Если ответ невозможно получить из базы,
верни NO_SQL.

Примеры:

Вопрос: Сколько устройств имеют признак BatError?
SQL:
SELECT COUNT(*) AS device_count
FROM latest_snapshots
WHERE bat_error = 1;

Вопрос: Сколько устройств работают от аккумулятора?
SQL:
SELECT COUNT(*) AS device_count
FROM latest_snapshots
WHERE on_battery = 1;

Вопрос: Какие 5 устройств имеют максимальную наработку?
SQL:
SELECT device_id, operating_hours
FROM latest_snapshots
WHERE operating_hours IS NOT NULL
ORDER BY operating_hours DESC, device_id
LIMIT 5;

Вопрос: Сколько устройств каждого типа?
SQL:
SELECT device_type, COUNT(*) AS device_count
FROM devices
GROUP BY device_type;

Возвращай только SQL-запрос или NO_SQL.
Не добавляй Markdown и пояснения.
"""


ANSWER_PROMPT = """
Ты помощник по анализу данных оборудования УРПТ.

Сформулируй краткий ответ на русском языке
на основании вопроса и результата SQL-запроса.

Используй только полученные данные.
Не изменяй числа и идентификаторы устройств.
Не придумывай дополнительные сведения.

Если получено несколько строк,
перечисли все полученные результаты.

Если результат пустой,
сообщи, что подходящих записей не найдено.

BatError означает наличие диагностического признака,
а не доказанную физическую неисправность аккумулятора.

Данные последних снимков характеризуют последнее
известное состояние, а не состояние в реальном времени.

Используй правильные грамматические формы слов.
"""


def ask_sql(question):
    # Генерация SQL-запроса
    sql = generate_answer(
        SQL_PROMPT,
        question
    ).strip()

    # Удаление Markdown-разметки
    if sql.startswith("```"):
        lines = sql.splitlines()
        sql = "\n".join(lines[1:-1]).strip()

    # Обработка отсутствия информации
    if sql.rstrip(";").strip().upper() == "NO_SQL":
        return {
            "question": question,
            "sql": None,
            "rows": [],
            "answer": "Извините, у меня нет этой информации."
        }

    # Проверка и выполнение SQL
    rows = execute_sql(sql)

    # Преобразование результата в JSON
    context = json.dumps(
        rows,
        ensure_ascii=False,
        default=str
    )

    # Формирование текстового ответа
    answer = generate_answer(
        ANSWER_PROMPT,
        f"Вопрос: {question}\n"
        f"Результат SQL: {context}"
    )

    return {
        "question": question,
        "sql": sql,
        "rows": rows,
        "answer": answer
    }
