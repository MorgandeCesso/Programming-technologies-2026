import json
from src.services.measurements import get_sensor_data, get_average, get_anomaly
for result in [get_sensor_data("TT101", 3), get_average("TT101", 5), get_anomaly("TT101"), get_anomaly("PT101"), get_sensor_data("XX999")]:
    print(json.dumps(result, ensure_ascii=False, indent=2))
