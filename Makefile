.PHONY: run-local test up down

run-local:
	DATABASE_URL=sqlite+pysqlite:///./eventintel.db uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

test:
	pytest -q

up:
	docker compose up --build

down:
	docker compose down -v
