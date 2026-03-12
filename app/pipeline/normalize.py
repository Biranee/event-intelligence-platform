from __future__ import annotations

from dataclasses import dataclass

from app.schemas import EventIn

SUPPORTED_EVENT_TYPES = {"temperature", "pressure", "vibration", "error_rate"}
STATUS_LEVELS = {"ok", "warning", "error"}

RANGE_BY_EVENT_TYPE = {
    "temperature": (15.0, 80.0, "C"),
    "pressure": (90.0, 130.0, "kPa"),
    "vibration": (0.0, 30.0, "mm_s"),
    "error_rate": (0.0, 5.0, "pct"),
}


@dataclass
class NormalizedData:
    value: float
    unit: str
    status: str
    criticality: int


def _to_temperature_c(value: float, unit: str) -> float:
    unit = unit.lower()
    if unit == "c":
        return value
    if unit == "f":
        return (value - 32.0) * 5.0 / 9.0
    if unit == "k":
        return value - 273.15
    raise ValueError(f"Unsupported temperature unit: {unit}")


def _to_pressure_kpa(value: float, unit: str) -> float:
    unit = unit.lower()
    if unit == "kpa":
        return value
    if unit == "bar":
        return value * 100.0
    if unit == "pa":
        return value / 1000.0
    raise ValueError(f"Unsupported pressure unit: {unit}")


def _to_vibration_mm_s(value: float, unit: str) -> float:
    unit = unit.lower()
    if unit == "mm_s":
        return value
    if unit == "g":
        return value * 9.81
    raise ValueError(f"Unsupported vibration unit: {unit}")


def _to_error_rate_pct(value: float, unit: str) -> float:
    unit = unit.lower()
    if unit == "pct":
        return value
    if unit == "fraction":
        return value * 100.0
    raise ValueError(f"Unsupported error_rate unit: {unit}")


def _compute_criticality(event_type: str, value: float, status: str) -> int:
    min_v, max_v, _ = RANGE_BY_EVENT_TYPE[event_type]
    span = max(max_v - min_v, 1e-6)

    if min_v <= value <= max_v:
        deviation_ratio = 0.0
    elif value < min_v:
        deviation_ratio = (min_v - value) / span
    else:
        deviation_ratio = (value - max_v) / span

    status_bonus = {"ok": 0, "warning": 15, "error": 30}.get(status, 0)
    score = min(100.0, max(0.0, deviation_ratio * 100.0 + status_bonus))
    return int(round(score))


def normalize_event(event: EventIn) -> NormalizedData:
    event_type = event.event_type.lower()
    if event_type not in SUPPORTED_EVENT_TYPES:
        raise ValueError(f"Unsupported event_type: {event_type}")

    status = (event.status or "ok").lower()
    if status not in STATUS_LEVELS:
        status = "warning"

    if event_type == "temperature":
        value = _to_temperature_c(event.value, event.unit)
    elif event_type == "pressure":
        value = _to_pressure_kpa(event.value, event.unit)
    elif event_type == "vibration":
        value = _to_vibration_mm_s(event.value, event.unit)
    else:
        value = _to_error_rate_pct(event.value, event.unit)

    _, _, unit = RANGE_BY_EVENT_TYPE[event_type]
    criticality = _compute_criticality(event_type, value, status)
    return NormalizedData(value=value, unit=unit, status=status, criticality=criticality)
