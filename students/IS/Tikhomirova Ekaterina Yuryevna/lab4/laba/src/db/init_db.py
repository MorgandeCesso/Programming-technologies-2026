from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from src.db.models import Sensor, Measurement
from src.db.session import Base, engine, SessionLocal
SENSORS = [
    dict(code="TT101", name="температура воды", unit="°C", min_value=60, max_value=95, object_name="ТЭЦ-1"),
    dict(code="PT101", name="давление воды", unit="МПа", min_value=0.4, max_value=1.2, object_name="ТЭЦ-1"),
    dict(code="FT101", name="расход воды", unit="м³/ч", min_value=100, max_value=500, object_name="ТЭЦ-2"),
    dict(code="VT101", name="напряжение", unit="кВ", min_value=5.7, max_value=6.3, object_name="ТЭЦ-3")
]
VALUES = {"TT101": [72,75,78,82,98], "PT101": [0.7,0.8,0.9,1.0,1.1], "FT101": [250,270,290,310,320], "VT101": [6.0,6.1,5.9,6.2,6.5]}
def init_db():
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if db.scalar(select(Sensor.id).limit(1)) is not None:
            return
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        for item in SENSORS:
            sensor = Sensor(**item)
            db.add(sensor)
            db.flush()
            values = VALUES[sensor.code]
            for index, value in enumerate(values):
                db.add(Measurement(sensor_id=sensor.id, measured_at=now-timedelta(seconds=(len(values)-1-index)*10), value=value, quality="good"))
        db.commit()
