from datetime import datetime, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.pipeline.normalize import normalize_event
from app.pipeline.processor import process_events
from app.schemas import EventIn


def test_normalize_temperature_from_fahrenheit() -> None:
    event = EventIn(
        source_id="sensor-01",
        event_type="temperature",
        value=212.0,
        unit="F",
        status="ok",
        timestamp=datetime.now(timezone.utc),
    )

    normalized = normalize_event(event)

    assert round(normalized.value, 1) == 100.0
    assert normalized.unit == "C"
    assert normalized.criticality > 0


def test_process_events_creates_anomalies() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    SessionLocal = sessionmaker(bind=engine)
    Base.metadata.create_all(bind=engine)

    events = [
        EventIn(
            source_id="sensor-01",
            event_type="temperature",
            value=45.0,
            unit="C",
            status="ok",
            timestamp=datetime.now(timezone.utc),
        ),
        EventIn(
            source_id="sensor-01",
            event_type="temperature",
            value=140.0,
            unit="C",
            status="error",
            timestamp=datetime.now(timezone.utc),
        ),
    ]

    with SessionLocal() as db:
        result = process_events(db, events)

    assert result["inserted_raw_events"] == 2
    assert result["inserted_normalized_events"] == 2
    assert result["anomalies_detected"] >= 1
    assert result["incidents_created"] >= 1
