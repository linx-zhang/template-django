.PHONY: setup migrate dev worker beat check down
PORT ?= 8050

setup:
	python3 scripts/init_env.py
	docker compose up -d --wait db
	cd backend && uv sync --locked
	$(MAKE) migrate

migrate:
	cd backend && uv run python manage.py migrate

dev:
	cd backend && uv run python manage.py runserver 127.0.0.1:$(PORT)

worker: CELERY_OPTIONS = -c 2
worker beat:
	docker compose --profile tasks up -d --wait redis
	cd backend && DJANGO_SETTINGS_MODULE=config.settings.development \
		uv run celery -A config.celery $@ -l INFO $(CELERY_OPTIONS)

check:
	cd backend && uv run ruff check . && uv run ruff format --check .
	cd backend && uv run python manage.py check && uv run python manage.py makemigrations --check --dry-run
	cd backend && uv run pytest -q

down:
	docker compose --profile tasks down
