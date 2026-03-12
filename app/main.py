from fastapi import Depends, FastAPI, Query
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import Base, engine, get_db
from app.models import Anomaly, Incident, MetricsSnapshot, NormalizedEvent, RawEvent
from app.pipeline.processor import process_events
from app.pipeline.simulate import generate_simulated_events
from app.schemas import (
    AnomalyOut,
    EventBatchIn,
    IncidentOut,
    IngestResponse,
    MetricsSummaryOut,
    SimulationRequest,
)

settings = get_settings()
app = FastAPI(title=settings.app_name, version="1.0.0")


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)


@app.get("/health")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/events/ingest", response_model=IngestResponse)
def ingest_events(payload: EventBatchIn, db: Session = Depends(get_db)) -> dict[str, int]:
    return process_events(db, payload.events)


@app.post("/events/simulate", response_model=IngestResponse)
def simulate_events(
    payload: SimulationRequest,
    db: Session = Depends(get_db),
) -> dict[str, int]:
    events = generate_simulated_events(count=payload.count, source_count=payload.source_count)
    return process_events(db, events)


@app.get("/anomalies", response_model=list[AnomalyOut])
def list_anomalies(
    limit: int = Query(default=50, ge=1, le=500),
    min_criticality: int = Query(default=0, ge=0, le=100),
    db: Session = Depends(get_db),
) -> list[Anomaly]:
    anomalies = db.scalars(
        select(Anomaly)
        .where(Anomaly.criticality >= min_criticality)
        .order_by(desc(Anomaly.created_at))
        .limit(limit)
    ).all()
    return anomalies


@app.get("/incidents", response_model=list[IncidentOut])
def list_incidents(
    limit: int = Query(default=50, ge=1, le=500),
    min_level: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[Incident]:
    level_order = {"low": 1, "medium": 2, "high": 3}
    stmt = select(Incident).order_by(desc(Incident.created_at)).limit(limit)
    incidents = db.scalars(stmt).all()

    if min_level is None:
        return incidents

    min_level = min_level.lower()
    threshold = level_order.get(min_level, 1)
    return [i for i in incidents if level_order.get(i.incident_level, 0) >= threshold]


@app.get("/metrics/summary", response_model=MetricsSummaryOut)
def metrics_summary(db: Session = Depends(get_db)) -> dict[str, int | float | str | None]:
    total_raw_events = db.scalar(select(func.count()).select_from(RawEvent)) or 0
    total_normalized_events = db.scalar(select(func.count()).select_from(NormalizedEvent)) or 0
    total_anomalies = db.scalar(select(func.count()).select_from(Anomaly)) or 0
    total_incidents = db.scalar(select(func.count()).select_from(Incident)) or 0

    avg_ingest_latency_ms = db.scalar(select(func.avg(NormalizedEvent.ingest_latency_ms))) or 0.0
    avg_processing_latency_ms = db.scalar(select(func.avg(NormalizedEvent.processing_latency_ms))) or 0.0

    latest_batch_at = db.scalar(select(func.max(MetricsSnapshot.created_at)))

    return {
        "total_raw_events": int(total_raw_events),
        "total_normalized_events": int(total_normalized_events),
        "total_anomalies": int(total_anomalies),
        "total_incidents": int(total_incidents),
        "avg_ingest_latency_ms": float(avg_ingest_latency_ms),
        "avg_processing_latency_ms": float(avg_processing_latency_ms),
        "latest_batch_at": latest_batch_at,
    }
