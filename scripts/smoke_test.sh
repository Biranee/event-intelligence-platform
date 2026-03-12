#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${1:-http://localhost:8000}"

print_json() {
  if command -v jq >/dev/null 2>&1; then
    jq .
  else
    python3 -m json.tool
  fi
}

echo "[1/5] Healthcheck"
curl -sS "$BASE_URL/health" | print_json

echo "[2/5] Simulate events"
curl -sS -X POST "$BASE_URL/events/simulate" \
  -H "Content-Type: application/json" \
  -d '{"count":100,"source_count":5}' | print_json

echo "[3/5] List anomalies"
curl -sS "$BASE_URL/anomalies?limit=5&min_criticality=40" | print_json

echo "[4/5] List incidents"
curl -sS "$BASE_URL/incidents?limit=5&min_level=low" | print_json

echo "[5/5] Metrics summary"
curl -sS "$BASE_URL/metrics/summary" | print_json

echo "Smoke test completed."
