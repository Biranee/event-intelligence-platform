from __future__ import annotations

from dataclasses import dataclass
from statistics import mean, pstdev

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models import NormalizedEvent
from app.pipeline.normalize import RANGE_BY_EVENT_TYPE

JUMP_THRESHOLDS = {
    "temperature": 15.0,
    "pressure": 20.0,
    "vibration": 10.0,
    "error_rate": 2.0,
}


@dataclass
class AnomalySignal:
    detection_method: str
    reason: str
    score: float
    criticality: int


def _rule_based_signals(
    *,
    event_type: str,
    value: float,
    status: str,
    criticality: int,
    previous_value: float | None,
) -> list[AnomalySignal]:
    signals: list[AnomalySignal] = []
    min_v, max_v, _ = RANGE_BY_EVENT_TYPE[event_type]

    if value < min_v or value > max_v:
        signals.append(
            AnomalySignal(
                detection_method="RULE",
                reason=f"Value out of nominal range [{min_v}, {max_v}]",
                score=abs(value - max_v) if value > max_v else abs(min_v - value),
                criticality=max(criticality, 60),
            )
        )

    if status == "error":
        signals.append(
            AnomalySignal(
                detection_method="RULE",
                reason="Status reported as error",
                score=1.0,
                criticality=max(criticality, 75),
            )
        )
    elif status == "warning" and criticality >= 30:
        signals.append(
            AnomalySignal(
                detection_method="RULE",
                reason="Status reported as warning",
                score=0.5,
                criticality=max(criticality, 45),
            )
        )

    jump_threshold = JUMP_THRESHOLDS[event_type]
    if previous_value is not None and abs(value - previous_value) >= jump_threshold:
        signals.append(
            AnomalySignal(
                detection_method="RULE",
                reason=f"Sudden jump detected (>={jump_threshold})",
                score=abs(value - previous_value),
                criticality=max(criticality, 65),
            )
        )

    return signals


def _statistical_signal(
    db: Session,
    *,
    source_id: str,
    event_type: str,
    value: float,
    criticality: int,
) -> AnomalySignal | None:
    recent_values = db.scalars(
        select(NormalizedEvent.value_normalized)
        .where(
            NormalizedEvent.source_id == source_id,
            NormalizedEvent.event_type == event_type,
        )
        .order_by(desc(NormalizedEvent.processed_time))
        .limit(50)
    ).all()

    if len(recent_values) < 10:
        return None

    mu = mean(recent_values)
    sigma = pstdev(recent_values)
    if sigma <= 1e-9:
        return None

    z_score = abs((value - mu) / sigma)
    if z_score < 2.8:
        return None

    return AnomalySignal(
        detection_method="STAT",
        reason=f"Abnormal statistical deviation (z={z_score:.2f})",
        score=z_score,
        criticality=max(criticality, min(100, int(z_score * 20))),
    )


def detect_anomalies(
    db: Session,
    *,
    source_id: str,
    event_type: str,
    value: float,
    status: str,
    criticality: int,
    previous_value: float | None,
) -> list[AnomalySignal]:
    signals = _rule_based_signals(
        event_type=event_type,
        value=value,
        status=status,
        criticality=criticality,
        previous_value=previous_value,
    )

    stat_signal = _statistical_signal(
        db,
        source_id=source_id,
        event_type=event_type,
        value=value,
        criticality=criticality,
    )
    if stat_signal:
        signals.append(stat_signal)

    return signals
