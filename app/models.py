from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class RawEvent(Base):
    __tablename__ = "raw_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_id: Mapped[str] = mapped_column(String(64), index=True)
    event_type: Mapped[str] = mapped_column(String(32), index=True)
    value_raw: Mapped[float] = mapped_column(Float)
    unit_raw: Mapped[str] = mapped_column(String(16))
    status_raw: Mapped[str] = mapped_column(String(16), default="ok")
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    received_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )

    normalized_event: Mapped["NormalizedEvent"] = relationship(
        back_populates="raw_event", uselist=False, cascade="all, delete-orphan"
    )


class NormalizedEvent(Base):
    __tablename__ = "normalized_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    raw_event_id: Mapped[int] = mapped_column(ForeignKey("raw_events.id"), unique=True)
    source_id: Mapped[str] = mapped_column(String(64), index=True)
    event_type: Mapped[str] = mapped_column(String(32), index=True)
    value_normalized: Mapped[float] = mapped_column(Float, index=True)
    unit_normalized: Mapped[str] = mapped_column(String(16))
    status_normalized: Mapped[str] = mapped_column(String(16), default="ok")
    criticality_score: Mapped[int] = mapped_column(Integer)
    ingest_latency_ms: Mapped[int] = mapped_column(Integer)
    processing_latency_ms: Mapped[int] = mapped_column(Integer)
    processed_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )

    raw_event: Mapped[RawEvent] = relationship(back_populates="normalized_event")
    anomalies: Mapped[list["Anomaly"]] = relationship(
        back_populates="normalized_event", cascade="all, delete-orphan"
    )


class Anomaly(Base):
    __tablename__ = "anomalies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    normalized_event_id: Mapped[int] = mapped_column(ForeignKey("normalized_events.id"), index=True)
    source_id: Mapped[str] = mapped_column(String(64), index=True)
    event_type: Mapped[str] = mapped_column(String(32), index=True)
    detection_method: Mapped[str] = mapped_column(String(16))
    reason: Mapped[str] = mapped_column(Text)
    score: Mapped[float] = mapped_column(Float, default=0.0)
    criticality: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )

    normalized_event: Mapped[NormalizedEvent] = relationship(back_populates="anomalies")


class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_id: Mapped[str] = mapped_column(String(64), index=True)
    event_type: Mapped[str] = mapped_column(String(32), index=True)
    anomaly_count: Mapped[int] = mapped_column(Integer)
    max_criticality: Mapped[int] = mapped_column(Integer)
    incident_level: Mapped[str] = mapped_column(String(16), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


class MetricsSnapshot(Base):
    __tablename__ = "metrics_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    batch_size: Mapped[int] = mapped_column(Integer)
    anomalies_detected: Mapped[int] = mapped_column(Integer)
    incidents_created: Mapped[int] = mapped_column(Integer)
    avg_ingest_latency_ms: Mapped[float] = mapped_column(Float)
    avg_processing_latency_ms: Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
