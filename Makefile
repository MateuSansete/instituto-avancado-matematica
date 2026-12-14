.PHONY: up down logs backend frontend test

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f

backend:
	cd backend && { test -f .env || cp .env.example .env; } && docker compose up -d --wait db && { test -d .venv || python -m venv .venv; } && .venv/bin/pip install -e '.[dev]' && .venv/bin/alembic upgrade head && .venv/bin/python -m scripts.seed && .venv/bin/uvicorn app.main:app --reload

frontend:
	cd frontend && npm install && npm run dev

test:
	cd backend && .venv/bin/pytest -q
