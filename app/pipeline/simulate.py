from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone

from app.schemas import EventIn


def _random_source_id(source_count: int) -> str:
    return f"sensor-{random.randint(1, source_count):02d}"


def generate_simulated_events(count: int, source_count: int = 5) -> list[EventIn]:
    now = datetime.now(timezone.utc)
    events: list[EventIn] = []

    event_templates = {
        "temperature": {"value": lambda: random.gauss(55, 8), "unit": "C"},
        "pressure": {"value": lambda: random.gauss(110, 6), "unit": "kPa"},
        "vibration": {"value": lambda: random.gauss(12, 4), "unit": "mm_s"},
        "error_rate": {"value": lambda: abs(random.gauss(1.8, 1.1)), "unit": "pct"},
    }

    event_types = list(event_templates.keys())

    for i in range(count):
        event_type = random.choice(event_types)
        template = event_templates[event_type]

        base_value = float(template["value"]())
        status = "ok"

        # About 10% of events are intentionally anomalous.
        if random.random() < 0.10:
            status = random.choice(["warning", "error"])
            if event_type == "temperature":
                base_value += random.choice([-35, 35])
            elif event_type == "pressure":
                base_value += random.choice([-40, 40])
            elif event_type == "vibration":
                base_value += random.choice([20, 30])
            else:
                base_value += random.choice([5, 8])

        event_time = now - timedelta(seconds=(count - i) * random.uniform(0.05, 0.25))

        events.append(
            EventIn(
                source_id=_random_source_id(source_count),
                event_type=event_type,
                value=round(base_value, 3),
                unit=template["unit"],
                status=status,
                timestamp=event_time,
            )
        )

    return events
