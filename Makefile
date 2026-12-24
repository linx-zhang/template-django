.PHONY: setup migrate dev worker beat check down
PORT ?= 8050

setup:
	python3 scripts/init_env.py
	docker compose up -d --wait db pgbouncer redis objectstore
	uv sync --locked
	$(MAKE) migrate
	uv run python manage.py ensure_bucket

migrate:
	DJANGO_DB_POOLED=0 uv run python manage.py migrate

dev:
	uv run python manage.py runserver 127.0.0.1:$(PORT)

worker: CELERY_OPTIONS = -c 2
worker beat:
	docker compose up -d --wait redis
	DJANGO_SETTINGS_MODULE=config.settings.development \
		uv run celery -A config.celery $@ -l INFO $(CELERY_OPTIONS)

check:
	uv run ruff check .
	uv run ruff format --check .
	uv run python manage.py check
	uv run python manage.py makemigrations --check --dry-run
	uv run pytest -q

down:
	docker compose down
