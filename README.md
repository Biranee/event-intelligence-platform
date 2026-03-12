# Plateforme d'intelligence événementielle (prototype)

Prototype de pipeline data de bout en bout pour traiter des événements simulés (logs / capteurs virtuels), détecter des anomalies, stocker les résultats dans PostgreSQL et les exposer via API REST.

## 1) Fonctionnalités

- Ingestion d'événements (`POST /events/ingest`)
- Génération d'événements simulés (`POST /events/simulate`)
- Nettoyage + normalisation (unités, statuts, types)
- Transformations métier (criticité, latence d'ingestion, latence de traitement)
- Détection d'anomalies:
  - règles métier (hors plage, statut erreur, saut brutal)
  - détection statistique simple (z-score)
- Stockage SQL (PostgreSQL) des événements bruts, normalisés, anomalies, incidents, métriques
- API d'exploitation (`/anomalies`, `/incidents`, `/metrics/summary`)

## 2) Stack

- Python 3.11
- FastAPI
- SQLAlchemy
- PostgreSQL
- Docker / Docker Compose

## 3) Lancer le projet

```bash
cd event-intelligence-platform
docker compose up --build
```

API disponible sur: <http://localhost:8000>

Swagger: <http://localhost:8000/docs>

## 4) Appels rapides

### 4.1 Générer un flux simulé

```bash
curl -X POST "http://localhost:8000/events/simulate" \
  -H "Content-Type: application/json" \
  -d '{"count": 200, "source_count": 8}'
```

### 4.2 Ingestion manuelle d'un batch

```bash
curl -X POST "http://localhost:8000/events/ingest" \
  -H "Content-Type: application/json" \
  -d '{
    "events": [
      {
        "source_id": "sensor-01",
        "event_type": "temperature",
        "value": 96.0,
        "unit": "C",
        "status": "warning",
        "timestamp": "2026-03-10T10:00:00Z"
      },
      {
        "source_id": "sensor-02",
        "event_type": "pressure",
        "value": 1.35,
        "unit": "bar",
        "status": "ok",
        "timestamp": "2026-03-10T10:00:01Z"
      }
    ]
  }'
```

### 4.3 Consulter anomalies / incidents / métriques

```bash
curl "http://localhost:8000/anomalies?limit=20&min_criticality=50"
curl "http://localhost:8000/incidents?limit=20&min_level=medium"
curl "http://localhost:8000/metrics/summary"
```

## 5) Schéma de données

- `raw_events`: événements tels que reçus
- `normalized_events`: événements validés + normalisés + enrichis
- `anomalies`: signaux détectés (RULE / STAT)
- `incidents`: regroupement opérationnel des anomalies
- `metrics_snapshots`: KPI batch (latence moyenne, volume, incidents)

## 6) Tests unitaires

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -q
```

## 7) Test rapide E2E (smoke test)

API déjà démarrée sur `http://localhost:8000`:

```bash
chmod +x scripts/smoke_test.sh
./scripts/smoke_test.sh
```

Si besoin, passer une URL custom:

```bash
./scripts/smoke_test.sh http://localhost:8000
```

## 8) Documents de présentation

- `docs/01_contexte_probleme_solution.md`
- `docs/02_plan_de_test.md`

## 9) Structure du projet

```text
event-intelligence-platform/
  app/
    config.py
    database.py
    main.py
    models.py
    schemas.py
    pipeline/
      normalize.py
      detect.py
      processor.py
      simulate.py
  tests/
    test_pipeline.py
  Dockerfile
  docker-compose.yml
  requirements.txt
```
