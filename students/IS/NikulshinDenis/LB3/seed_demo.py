import random

from datetime import datetime, timedelta
from db.connection import get_connection


def seed_demo():
    rng = random.Random(42)

    devices = []
    snapshots = []

    device_types = [
        "УРПТ-485.7",
        "УРПТ-ИС(LiPo)",
        "УРПТ-ИС(Pb)"
    ]

    base_date = datetime(2026, 1, 1)

    snapshot_id = 1

    for device_id in range(1, 31):
        device_type = device_types[
            (device_id - 1) % 3
        ]

        devices.append((
            device_id,
            device_type
        ))

        operating_hours = rng.randint(
            1000, 30000
        )

        for day in range(2):
            snapshots.append((
                snapshot_id,
                device_id,
                base_date + timedelta(days=day),
                operating_hours + day * 24,
                rng.randint(1, 100),
                rng.randint(0, 1),
                rng.randint(0, 1),
                rng.randint(0, 1),
                rng.randint(0, 1)
            ))

            snapshot_id += 1

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("SELECT COUNT(*) FROM devices")

            if cur.fetchone()[0] > 0:
                print(
                    "Таблица devices уже содержит данные. "
                    "Генерация отменена."
                )
                return

            cur.executemany("""
                INSERT INTO devices (
                    id,
                    device_type
                )
                VALUES (%s, %s)
            """, devices)

            cur.executemany("""
                INSERT INTO snapshots (
                    id,
                    device_id,
                    measured_at,
                    operating_hours,
                    uptime_hours,
                    bcc_state,
                    bat_error,
                    on_battery,
                    bat_low
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s
                )
            """, snapshots)

    print("Демонстрационные данные созданы.")
    print(f"Устройства: {len(devices)}")
    print(f"Снимки: {len(snapshots)}")


if __name__ == "__main__":
    seed_demo()
