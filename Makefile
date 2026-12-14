.PHONY: up down logs backend frontend test

POSTGRES_PORT ?= 5433
DEV_API_PORT ?= 8002
DEV_WEB_PORT ?= 5175

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f

backend:
	cd backend && { test -f .env || cp .env.example .env; } && export POSTGRES_PORT=$(POSTGRES_PORT) && docker compose up -d --wait db && { test -d .venv || python3 -m venv .venv; } && .venv/bin/pip install -e '.[dev]' && export DATABASE_URL=postgresql+psycopg://iam:iam@localhost:$(POSTGRES_PORT)/iam TEST_DATABASE_URL=postgresql+psycopg://iam:iam@localhost:$(POSTGRES_PORT)/iam_test CORS_ORIGINS='["http://localhost:5173","http://localhost:5174","http://localhost:5175","http://localhost:8080"]' && .venv/bin/alembic upgrade head && .venv/bin/python -m scripts.seed && .venv/bin/uvicorn app.main:app --reload --port $(DEV_API_PORT)

frontend:
	cd frontend && npm install && VITE_API_BASE_URL=$${VITE_API_BASE_URL:-http://localhost:$(DEV_API_PORT)/api/v1} npm run dev -- --host 0.0.0.0 --port $(DEV_WEB_PORT)

test:
	cd backend && TEST_DATABASE_URL=postgresql+psycopg://iam:iam@localhost:$(POSTGRES_PORT)/iam_test .venv/bin/pytest -q
