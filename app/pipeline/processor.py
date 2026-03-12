from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models import Anomaly, Incident, MetricsSnapshot, NormalizedEvent, RawEvent
from app.pipeline.detect import detect_anomalies
from app.pipeline.normalize import normalize_event
from app.schemas import EventIn


def _to_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _incident_level(max_criticality: int, anomaly_count: int) -> str:
    if max_criticality >= 80 or anomaly_count >= 4:
        return "high"
    if max_criticality >= 60 or anomaly_count >= 2:
        return "medium"
    return "low"


def process_events(db: Session, events: list[EventIn]) -> dict[str, int]:
    inserted_raw_events = 0
    inserted_normalized_events = 0
    anomalies_detected = 0
    incidents_created = 0
    dropped_events = 0

    ingest_latencies: list[int] = []
    processing_latencies: list[int] = []
    incident_buckets: dict[tuple[str, str], list[int]] = defaultdict(list)

    try:
        for event in events:
            received_at = datetime.now(timezone.utc)
            event_time_utc = _to_utc(event.timestamp)

            raw_event = RawEvent(
                source_id=event.source_id,
                event_type=event.event_type,
                value_raw=event.value,
                unit_raw=event.unit,
                status_raw=event.status or "ok",
                event_time=event_time_utc,
                received_time=received_at,
            )
            db.add(raw_event)
            db.flush()
            inserted_raw_events += 1

            try:
                normalized_data = normalize_event(event)
            except ValueError:
                dropped_events += 1
                continue

            previous_value = db.scalar(
                select(NormalizedEvent.value_normalized)
                .where(
                    NormalizedEvent.source_id == event.source_id,
                    NormalizedEvent.event_type == event.event_type,
                )
                .order_by(desc(NormalizedEvent.processed_time))
                .limit(1)
            )

            now = datetime.now(timezone.utc)
            ingest_latency_ms = max(0, int((received_at - event_time_utc).total_seconds() * 1000))
            processing_latency_ms = max(0, int((now - received_at).total_seconds() * 1000))

            normalized_event = NormalizedEvent(
                raw_event_id=raw_event.id,
                source_id=event.source_id,
                event_type=event.event_type,
                value_normalized=normalized_data.value,
                unit_normalized=normalized_data.unit,
                status_normalized=normalized_data.status,
                criticality_score=normalized_data.criticality,
                ingest_latency_ms=ingest_latency_ms,
                processing_latency_ms=processing_latency_ms,
                processed_time=now,
            )
            db.add(normalized_event)
            db.flush()
            inserted_normalized_events += 1

            ingest_latencies.append(ingest_latency_ms)
            processing_latencies.append(processing_latency_ms)

            signals = detect_anomalies(
                db,
                source_id=event.source_id,
                event_type=event.event_type,
                value=normalized_data.value,
                status=normalized_data.status,
                criticality=normalized_data.criticality,
                previous_value=previous_value,
            )

            for signal in signals:
                anomaly = Anomaly(
                    normalized_event_id=normalized_event.id,
                    source_id=event.source_id,
                    event_type=event.event_type,
                    detection_method=signal.detection_method,
                    reason=signal.reason,
                    score=signal.score,
                    criticality=signal.criticality,
                )
                db.add(anomaly)
                anomalies_detected += 1
                incident_buckets[(event.source_id, event.event_type)].append(signal.criticality)

        for (source_id, event_type), criticalities in incident_buckets.items():
            if not criticalities:
                continue
            incident = Incident(
                source_id=source_id,
                event_type=event_type,
                anomaly_count=len(criticalities),
                max_criticality=max(criticalities),
                incident_level=_incident_level(max(criticalities), len(criticalities)),
            )
            db.add(incident)
            incidents_created += 1

        avg_ingest_latency = sum(ingest_latencies) / len(ingest_latencies) if ingest_latencies else 0.0
        avg_processing_latency = (
            sum(processing_latencies) / len(processing_latencies) if processing_latencies else 0.0
        )

        snapshot = MetricsSnapshot(
            batch_size=inserted_normalized_events,
            anomalies_detected=anomalies_detected,
            incidents_created=incidents_created,
            avg_ingest_latency_ms=avg_ingest_latency,
            avg_processing_latency_ms=avg_processing_latency,
        )
        db.add(snapshot)

        db.commit()
    except Exception:
        db.rollback()
        raise

    return {
        "inserted_raw_events": inserted_raw_events,
        "inserted_normalized_events": inserted_normalized_events,
        "anomalies_detected": anomalies_detected,
        "incidents_created": incidents_created,
        "dropped_events": dropped_events,
    }
