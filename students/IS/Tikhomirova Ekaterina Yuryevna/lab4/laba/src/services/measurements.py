from datetime import datetime, timezone
from sqlalchemy import select
from src.db.models import Sensor, Measurement
from src.db.session import SessionLocal

def get_sensor_data(sensor_code: str, limit: int = 5) -> dict:
    code = sensor_code.strip().upper()
    if not 1 <= limit <= 100:
        return {"error": "количество измерений должно быть от 1 до 100"}
    with SessionLocal() as db:
        sensor = db.scalar(select(Sensor).where(Sensor.code == code))
        if sensor is None:
            return {"error": "датчик не найден", "sensor_code": code}
        measurements = db.scalars(select(Measurement).where(Measurement.sensor_id == sensor.id).order_by(Measurement.measured_at.desc(), Measurement.id.desc()).limit(limit)).all()
        now = datetime.now(timezone.utc)
        rows = []
        for item in measurements:
            measured_at = item.measured_at.replace(tzinfo=timezone.utc)
            age = (now - measured_at).total_seconds()
            is_stale = age > 60
            rows.append({"measured_at": measured_at.isoformat(), "value": item.value, "quality": item.quality, "is_stale": is_stale, "freshness": ("измерение устарело" if is_stale else "измерение актуально")})
        return {"sensor_code": sensor.code, "sensor_name": sensor.name, "object_name": sensor.object_name, "unit": sensor.unit, "min_value": sensor.min_value, "max_value": sensor.max_value, "measurements": rows}

def get_average(sensor_code: str, limit: int = 5) -> dict:
    data = get_sensor_data(sensor_code, limit)
    if "error" in data:
        return data
    values = [item["value"] for item in data["measurements"] if item["quality"] == "good"]
    if not values:
        return {"error": "нет достоверных измерений", "sensor_code": data["sensor_code"]}
    return {"sensor_code": data["sensor_code"], "sensor_name": data["sensor_name"], "average": round(sum(values) / len(values), 4), "unit": data["unit"], "measurement_count": len(values)}

def get_anomaly(sensor_code: str) -> dict:
    data = get_sensor_data(sensor_code, 1)
    if "error" in data:
        return data
    if not data["measurements"]:
        return {"error": "измерения отсутствуют", "sensor_code": data["sensor_code"]}
    measurement = data["measurements"][0]
    value = measurement["value"]
    if measurement["quality"] != "good":
        status = "unknown"
        is_anomaly = None
        conclusion = "невозможно определить отклонение"
    elif value < data["min_value"]:
        status = "below_normal"
        is_anomaly = True
        conclusion = "значение ниже нормы"
    elif value > data["max_value"]:
        status = "above_normal"
        is_anomaly = True
        conclusion = "значение выше нормы"
    else:
        status = "normal"
        is_anomaly = False
        conclusion = "значение в пределах нормы"
    return {"sensor_code": data["sensor_code"], "sensor_name": data["sensor_name"], "value": value, "unit": data["unit"], "min_value": data["min_value"], "max_value": data["max_value"], "quality": measurement["quality"], "measured_at": measurement["measured_at"], "is_stale": measurement["is_stale"], "freshness": measurement["freshness"], "is_anomaly": is_anomaly, "status": status, "conclusion": conclusion}
