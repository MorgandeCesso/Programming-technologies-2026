
import psycopg
import sqlglot

from sqlglot import exp
from psycopg.rows import dict_row
from config import READONLY_DATABASE_URL


ALLOWED_TABLES = {
    "devices",
    "snapshots",
    "latest_snapshots",
    "register_values"
}

ALLOWED_FUNCTIONS = {
    "COUNT", "SUM", "AVG", "MIN", "MAX",
    "ROUND", "COALESCE"
}


def validate_sql(sql):
    statements = sqlglot.parse(sql, read="postgres")

    if len(statements) != 1:
        raise ValueError("Only one query is allowed")

    statement = statements[0]

    if not isinstance(statement, exp.Select):
        raise ValueError("Only SELECT is allowed")

    # Проверка запрещённых операций
    for node in statement.walk():
        if isinstance(node, (
            exp.Insert, exp.Update, exp.Delete,
            exp.Create, exp.Drop, exp.Alter,
            exp.Into, exp.Lock, exp.Command
        )):
            raise ValueError("Forbidden SQL operation")

    # Проверка разрешённых таблиц
    tables = list(statement.find_all(exp.Table))

    if not tables:
        raise ValueError("No equipment tables found")

    for table in tables:
        if (
            table.name not in ALLOWED_TABLES
            or table.db not in ("", "public")
            or table.catalog
        ):
            raise ValueError("Forbidden table")

    # Проверка SQL-функций
    for function in statement.find_all(exp.Func):

        # Логические операторы не являются
        # запрещёнными SQL-функциями
        if isinstance(function, (exp.And, exp.Or, exp.Not)):
            continue

        name = (
            function.name.upper()
            if isinstance(function, exp.Anonymous)
            else function.sql_name().upper()
        )

        if name not in ALLOWED_FUNCTIONS:
            raise ValueError(
                f"Forbidden SQL function: {name}"
            )

    return statement.sql(dialect="postgres")


def execute_sql(sql):
    safe_sql = validate_sql(sql)

    with psycopg.connect(
        READONLY_DATABASE_URL,
        row_factory=dict_row
    ) as conn:

        conn.read_only = True

        with conn.cursor() as cur:
            cur.execute(
                "SET LOCAL statement_timeout = '5s'"
            )

            cur.execute(
                f"SELECT * FROM ({safe_sql}) AS result LIMIT 100"
            )

            return cur.fetchall()
