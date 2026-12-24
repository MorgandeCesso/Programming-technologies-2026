import json
import math

from langchain.tools import tool

from db.repository import (
    get_battery,
    get_latest_measurement,
    get_measurements
)


def dump(data):
    return json.dumps(
        data,
        ensure_ascii=False,
        default=str
    )


@tool
def get_battery_status(code: str) -> str:
    """Получает паспортные характеристики и последнее
    диагностическое измерение аккумулятора по его коду.
    """

    battery = get_battery(code)

    if battery is None:
        return dump({"error": "Аккумулятор не найден"})

    measurement = get_latest_measurement(code)

    return dump({
        "battery": battery,
        "latest_measurement": measurement
    })


@tool
def get_battery_history(code: str, limit: int = 10) -> str:
    """Получает историю диагностических измерений
    аккумулятора. Используется для анализа изменения
    напряжения, температуры, заряда и ёмкости.
    """

    battery = get_battery(code)

    if battery is None:
        return dump({"error": "Аккумулятор не найден"})

    if not 1 <= limit <= 100:
        return dump({"error": "Допустимый лимит от 1 до 100"})

    return dump({
        "battery": battery,
        "measurements": get_measurements(code, limit)
    })


@tool
def calculate_soh(
    nominal_capacity: float,
    full_charge_capacity: float
) -> str:
    """Рассчитывает SOH в процентах как отношение ёмкости
    при полном заряде к номинальной ёмкости, умноженное
    на 100. Используй достоверные данные аккумулятора.
    """

    if not all(map(math.isfinite, [
        nominal_capacity,
        full_charge_capacity
    ])):
        return dump({"error": "Некорректные значения ёмкости"})

    if nominal_capacity <= 0 or full_charge_capacity < 0:
        return dump({"error": "Некорректные значения ёмкости"})

    soh = full_charge_capacity / nominal_capacity * 100

    return dump({
        "nominal_capacity_ah": nominal_capacity,
        "full_charge_capacity_ah": full_charge_capacity,
        "formula": "full_charge_capacity / nominal_capacity * 100",
        "soh_percent": round(soh, 2)
    })


@tool
def check_battery_anomalies(code: str) -> str:
    """Проверяет достоверность диагностики и снижение
    ёмкости аккумулятора по условному учебному критерию.
    """

    battery = get_battery(code)

    if battery is None:
        return dump({"error": "Аккумулятор не найден"})

    measurement = get_latest_measurement(code)

    if (
        measurement is None
        or not measurement["data_valid"]
        or measurement["full_charge_capacity"] is None
    ):
        return dump({
            "code": battery["code"],
            "status": "unknown",
            "message": "Нет достоверных диагностических данных"
        })

    soh = round(
        measurement["full_charge_capacity"]
        / battery["nominal_capacity"] * 100,
        2
    )

    anomalies = []

    if soh < 80:
        anomalies.append("SOH ниже учебного порога 80%")

    return dump({
        "code": battery["code"],
        "measured_at": measurement["measured_at"],
        "soh_percent": soh,
        "anomalies": anomalies,
        "status": "warning" if anomalies else "normal",
        "educational_data": True
    })

@tool
def search_documents(query: str) -> str:
    """Ищет информацию в документах базы знаний.
    Используется для получения определений, правил
    диагностики и учебных регламентов анализа АКБ.
    """

    from config import TOP_K
    from logic.embeddings import embed_query
    from db.repository import search_chunks

    if not query.strip():
        return dump({"error": "Пустой поисковый запрос"})

    vector = embed_query(query)
    results = search_chunks(vector, top_k=TOP_K)

    for row in results:
        row["similarity"] = round(
            float(row["similarity"]), 4
        )

    return dump({"documents": results})

TOOLS = [
    get_battery_status,
    get_battery_history,
    calculate_soh,
    check_battery_anomalies,
    search_documents
]