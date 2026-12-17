import json
from langchain.tools import tool
from src.services.measurements import get_sensor_data, get_average, get_anomaly

@tool
def get_measurements(sensor_code: str, limit: int = 5) -> str:
    """Получает показания датчика. Для последнего измерения передай limit=1."""
    return json.dumps(get_sensor_data(sensor_code, limit), ensure_ascii=False)

@tool
def calculate_average(sensor_code: str, limit: int = 5) -> str:
    """Рассчитывает среднее значение измерений датчика."""
    return json.dumps(get_average(sensor_code, limit), ensure_ascii=False)

@tool
def check_anomaly(sensor_code: str) -> str:
    """Проверяет наличие аномалии или отклонения показаний датчика от нормы."""
    return json.dumps(get_anomaly(sensor_code), ensure_ascii=False)
