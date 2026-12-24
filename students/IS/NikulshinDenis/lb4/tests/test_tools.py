import json

import pytest

from db.repository import normalize_code
from logic import tools


@pytest.mark.parametrize("code", [
    "001",
    "1",
    "AKB-001",
    "АКБ-001",
    "АКБ001"
])
def test_normalize_code(code):
    assert normalize_code(code) == "АКБ-001"


@pytest.mark.parametrize("nominal, capacity, expected", [
    (12, 9, 75),
    (9, 8.1, 90),
    (7, 4.2, 60),
    (12, 12, 100),
    (12, 0, 0)
])
def test_calculate_soh(nominal, capacity, expected):
    result = json.loads(
        tools.calculate_soh.invoke({
            "nominal_capacity": nominal,
            "full_charge_capacity": capacity
        })
    )

    assert result["soh_percent"] == expected


@pytest.mark.parametrize("nominal, capacity", [
    (0, 9),
    (-12, 9),
    (12, -9)
])
def test_invalid_capacity(nominal, capacity):
    result = json.loads(
        tools.calculate_soh.invoke({
            "nominal_capacity": nominal,
            "full_charge_capacity": capacity
        })
    )

    assert "error" in result


@pytest.mark.parametrize("capacity, expected", [
    (12, "normal"),
    (9.6, "normal"),
    (9, "warning")
])
def test_anomalies(monkeypatch, capacity, expected):
    monkeypatch.setattr(
        tools,
        "get_battery",
        lambda code: {
            "code": code,
            "nominal_capacity": 12
        }
    )

    monkeypatch.setattr(
        tools,
        "get_latest_measurement",
        lambda code: {
            "measured_at": "2026-12-21",
            "data_valid": True,
            "full_charge_capacity": capacity
        }
    )

    result = json.loads(
        tools.check_battery_anomalies.invoke({
            "code": "АКБ-001"
        })
    )

    assert result["status"] == expected


def test_invalid_measurement(monkeypatch):
    monkeypatch.setattr(
        tools,
        "get_battery",
        lambda code: {
            "code": code,
            "nominal_capacity": 12
        }
    )

    monkeypatch.setattr(
        tools,
        "get_latest_measurement",
        lambda code: {
            "data_valid": False,
            "full_charge_capacity": None
        }
    )

    result = json.loads(
        tools.check_battery_anomalies.invoke({
            "code": "АКБ-004"
        })
    )

    assert result["status"] == "unknown"
    assert "soh_percent" not in result


def test_unknown_battery(monkeypatch):
    monkeypatch.setattr(
        tools,
        "get_battery",
        lambda code: None
    )

    result = json.loads(
        tools.get_battery_status.invoke({
            "code": "АКБ-999"
        })
    )

    assert "error" in result