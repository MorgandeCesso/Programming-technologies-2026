import pytest

from db.sql_repository import validate_sql


@pytest.mark.parametrize("sql", [
    "SELECT COUNT(*) FROM devices;",
    "SELECT * FROM latest_snapshots;",
    "SELECT * FROM snapshots WHERE bat_error = 1;",
    "SELECT * FROM latest_snapshots WHERE bat_error = 1 AND on_battery = 0;",
    "SELECT * FROM devices WHERE id = 1 OR id = 2;",
    "SELECT * FROM devices WHERE NOT id = 1;",
    "SELECT device_type, COUNT(*) FROM devices GROUP BY device_type;",
    "SELECT d.id FROM devices d JOIN latest_snapshots l ON d.id = l.device_id;"
])
def test_valid_sql(sql):
    assert validate_sql(sql)


@pytest.mark.parametrize("sql", [
    "DELETE FROM devices;",
    "DROP TABLE devices;",
    "UPDATE devices SET device_type = 'test';",
    "INSERT INTO devices VALUES (100, 'test');",
    "SELECT * FROM pg_user;",
    "SELECT * FROM information_schema.tables;",
    "SELECT * FROM documents;",
    "SELECT * FROM devices; DELETE FROM devices;",
    "SELECT pg_sleep(10) FROM devices;",
    "SELECT * INTO new_table FROM devices;"
])
def test_forbidden_sql(sql):
    with pytest.raises(ValueError):
        validate_sql(sql)
