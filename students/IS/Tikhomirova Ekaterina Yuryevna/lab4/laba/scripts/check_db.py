from sqlalchemy import select
from src.db.models import Sensor, Measurement
from src.db.session import SessionLocal

with SessionLocal() as db:
    sensors = db.scalars(select(Sensor)).all()
    measurements = db.scalars(select(Measurement)).all()
    print("количество датчиков:", len(sensors))
    print("количество измерений:", len(measurements))
    for sensor in sensors:
        print("\nдатчик:", sensor.code)
        print("название:", sensor.name)
        print("объект:", sensor.object_name)
        print("единица измерения:", sensor.unit)
        print("допустимый диапазон:", sensor.min_value, "-", sensor.max_value)
        for item in db.scalars(select(Measurement).where(Measurement.sensor_id == sensor.id).order_by(Measurement.measured_at)).all():
            print(item.measured_at, item.value, item.quality)
