.PHONY: up down build migrate superuser shell logs backend-logs frontend-logs ollama-pull test lint

# Docker Compose shortcut
DC = docker compose -f docker-compose.local.yml

# ──────────────────────────────────────────────
# Lifecycle
# ──────────────────────────────────────────────

up:
	$(DC) up -d

down:
	$(DC) down

build:
	$(DC) build

restart:
	$(DC) restart

# ──────────────────────────────────────────────
# Django management
# ──────────────────────────────────────────────

migrate:
	$(DC) exec django python manage.py migrate

makemigrations:
	$(DC) exec django python manage.py makemigrations

superuser:
	$(DC) exec django python manage.py createsuperuser

shell:
	$(DC) exec django python manage.py shell_plus

collectstatic:
	$(DC) exec django python manage.py collectstatic --noinput

# ──────────────────────────────────────────────
# Logs
# ──────────────────────────────────────────────

logs:
	$(DC) logs -f

backend-logs:
	$(DC) logs -f django

frontend-logs:
	$(DC) logs -f frontend

# ──────────────────────────────────────────────
# Ollama
# ──────────────────────────────────────────────

ollama-pull:
	$(DC) exec ollama ollama pull llama3.2

# ──────────────────────────────────────────────
# Testing & Linting
# ──────────────────────────────────────────────

test:
	$(DC) exec django pytest

lint:
	$(DC) exec django ruff check .

# ──────────────────────────────────────────────
# Database
# ──────────────────────────────────────────────

dbshell:
	$(DC) exec postgres psql -U debug -d walters

# ──────────────────────────────────────────────
# Full reset
# ──────────────────────────────────────────────

reset: down
	docker volume rm walters_local_postgres_data walters_local_redis_data || true
	$(DC) up -d
	$(DC) exec django python manage.py migrate
