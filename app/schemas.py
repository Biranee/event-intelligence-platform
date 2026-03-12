from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EventIn(BaseModel):
    source_id: str = Field(min_length=1, max_length=64)
    event_type: str = Field(min_length=1, max_length=32)
    value: float
    unit: str = Field(min_length=1, max_length=16)
    status: str | None = Field(default="ok", max_length=16)
    timestamp: datetime

    @field_validator("event_type")
    @classmethod
    def normalize_event_type(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("unit")
    @classmethod
    def normalize_unit(cls, value: str) -> str:
        return value.strip()

    @field_validator("status")
    @classmethod
    def normalize_status(cls, value: str | None) -> str:
        if value is None:
            return "ok"
        return value.strip().lower()


class EventBatchIn(BaseModel):
    events: list[EventIn] = Field(min_length=1, max_length=2000)


class IngestResponse(BaseModel):
    inserted_raw_events: int
    inserted_normalized_events: int
    anomalies_detected: int
    incidents_created: int
    dropped_events: int


class AnomalyOut(BaseModel):
    id: int
    source_id: str
    event_type: str
    detection_method: str
    reason: str
    score: float
    criticality: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class IncidentOut(BaseModel):
    id: int
    source_id: str
    event_type: str
    anomaly_count: int
    max_criticality: int
    incident_level: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MetricsSummaryOut(BaseModel):
    total_raw_events: int
    total_normalized_events: int
    total_anomalies: int
    total_incidents: int
    avg_ingest_latency_ms: float
    avg_processing_latency_ms: float
    latest_batch_at: datetime | None


class SimulationRequest(BaseModel):
    count: int = Field(default=100, ge=1, le=5000)
    source_count: int = Field(default=5, ge=1, le=100)
