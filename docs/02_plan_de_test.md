# Plan De Test (Prototype Event Intelligence)

## 1) Objectif Du Plan

Valider chaque maillon du pipeline:

1. ingestion,
2. normalisation,
3. transformations métier,
4. détection d'anomalies,
5. stockage SQL,
6. exposition API.

## 2) Pré-requis

Option A (recommandée): Docker disponible.

```bash
cd event-intelligence-platform
docker compose up --build
```

Option B (sans Docker): exécution locale avec SQLite.

```bash
cd event-intelligence-platform
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
DATABASE_URL=sqlite+pysqlite:///./eventintel.db uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## 3) Cas De Test Par Brique

### T1 - Santé API

- But: vérifier que le service démarre.
- Commande:

```bash
curl -sS http://localhost:8000/health
```

- Attendu: `{"status":"ok"}`.

### T2 - Ingestion D'Un Batch Valide

- But: valider le flux ingestion -> traitement -> stockage.
- Commande:

```bash
curl -sS -X POST "http://localhost:8000/events/ingest" \
  -H "Content-Type: application/json" \
  -d '{
    "events": [
      {
        "source_id": "sensor-01",
        "event_type": "temperature",
        "value": 45.0,
        "unit": "C",
        "status": "ok",
        "timestamp": "2026-03-10T10:00:00Z"
      },
      {
        "source_id": "sensor-01",
        "event_type": "temperature",
        "value": 140.0,
        "unit": "C",
        "status": "error",
        "timestamp": "2026-03-10T10:00:01Z"
      }
    ]
  }'
```

- Attendu:
  - `inserted_raw_events = 2`,
  - `inserted_normalized_events = 2`,
  - `anomalies_detected >= 1`,
  - `incidents_created >= 1`.

### T3 - Simulation De Flux

- But: injecter du volume rapidement pour valider la stabilité.
- Commande:

```bash
curl -sS -X POST "http://localhost:8000/events/simulate" \
  -H "Content-Type: application/json" \
  -d '{"count": 200, "source_count": 8}'
```

- Attendu:
  - batch traité sans erreur HTTP,
  - anomalies et incidents potentiellement > 0.

### T4 - Consultation Anomalies

- But: vérifier l'exposition des détections.
- Commande:

```bash
curl -sS "http://localhost:8000/anomalies?limit=20&min_criticality=50"
```

- Attendu:
  - tableau JSON,
  - champs présents: `source_id`, `event_type`, `detection_method`, `reason`, `criticality`.

### T5 - Consultation Incidents

- But: vérifier l'agrégation opérationnelle.
- Commande:

```bash
curl -sS "http://localhost:8000/incidents?limit=20&min_level=medium"
```

- Attendu:
  - incidents classés (`low`, `medium`, `high`),
  - présence de `anomaly_count` et `max_criticality`.

### T6 - KPI Globaux

- But: vérifier les indicateurs de pilotage.
- Commande:

```bash
curl -sS "http://localhost:8000/metrics/summary"
```

- Attendu:
  - compteurs cohérents (`total_raw_events`, `total_anomalies`, etc.),
  - latences moyennes numériques (`avg_ingest_latency_ms`, `avg_processing_latency_ms`).

### T7 - Validation Des Erreurs De Schéma

- But: vérifier la robustesse des entrées.
- Commande:

```bash
curl -sS -X POST "http://localhost:8000/events/ingest" \
  -H "Content-Type: application/json" \
  -d '{"events":[{"source_id":"","event_type":"temperature","value":10,"unit":"C","timestamp":"2026-03-10T10:00:00Z"}]}'
```

- Attendu:
  - réponse HTTP `422` (validation FastAPI/Pydantic).

## 4) Tests Automatisés Python

Le projet inclut des tests unitaires sur normalisation + pipeline:

```bash
cd event-intelligence-platform
source .venv/bin/activate
pytest -q
```

Attendu: `2 passed`.

## 5) Checklist De Validation Finale

- API disponible sur `http://localhost:8000/docs`.
- Ingestion et simulation fonctionnelles.
- Anomalies retournées avec méthode `RULE` ou `STAT`.
- Incidents générés quand des anomalies sont présentes.
- KPI consultables via `/metrics/summary`.
- Tests unitaires verts.
