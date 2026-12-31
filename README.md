# ecommerce-platform

Production-oriented Django foundation for a modular, multi-business e-commerce platform.

## Phase

Phase 2 adds tenant-scoped product catalog models and APIs, category hierarchy, attributes, variants, media initialization and processing, inventory adjustments, Redis catalog caching, idempotency, and Prometheus-compatible metrics. The business onboarding API has been restored and a first-pass cart/checkout/order foundation has been added. Online payment gateways are intentionally not used. Offline mobile-money and MoMo Pay instructions, customer payment-reference submissions, and business verification APIs are implemented, with initial business payment-settings and customer payment screens. Shipping/fulfillment, customer profiles, full order status workflows, and a business payment-review screen remain outstanding.

## Technology stack

- Python 3.12 and Django 5.2 LTS
- Django REST Framework 3.16
- PostgreSQL 17
- Redis 7.4
- Celery 5.5
- Channels 4.3, Daphne 4.2, channels-redis 4.3
- django-storages 1.14, boto3, MinIO
- Nginx
- Ruff, pytest, coverage, pre-commit
- drf-spectacular OpenAPI

Dependencies are pinned in `requirements.lock`, generated with hashes.

## Requirements

- Docker with Docker Compose
- Python 3.12 for non-container development
- A GitHub remote is optional

## Local installation

```bash
cp .env.example .env
docker compose up --build
```

The application is available through Nginx at `http://localhost`. PostgreSQL is bound only to `127.0.0.1:5432`, Redis to `127.0.0.1:6379`, and MinIO to `127.0.0.1:9000/9001`.

Native virtualenv setup:

```bash
python3.12 -m venv .venv
. .venv/bin/activate
pip install --require-hashes -r requirements.lock
python manage.py migrate
python manage.py runserver
```

Set `DJANGO_SETTINGS_MODULE=config.settings.development` when using native development.

## Environment configuration

Copy `.env.example` to `.env`. Never commit `.env` or production secrets. The settings modules require externalized database, Redis, Celery, storage, and security configuration. Production must use `config.settings.production` and a strong `DJANGO_SECRET_KEY`.

## Docker commands

```bash
docker compose up --build
docker compose ps
docker compose logs -f web
docker compose down
docker compose down -v  # removes local development data
docker compose -f compose.prod.yaml up -d --build
```

## Database commands

```bash
docker compose exec web python manage.py migrate
docker compose exec web python manage.py makemigrations
docker compose exec postgres pg_dump -U ecommerce ecommerce > backup.sql
```

Before the first application migration, Phase 1 must add a custom user model and configure `AUTH_USER_MODEL` before any model migration. Do not create user foreign keys in Phase 0.

## Celery commands

```bash
docker compose exec celery_worker celery -A config inspect ping
docker compose exec web celery -A config call common.health_check_task
docker compose logs -f celery_worker
```

## WebSocket testing

Connect to `ws://localhost/ws/health/` and send:

```json
{"type":"ping"}
```

Expected:

```json
{"type":"pong"}
```

## Tests

```bash
pytest
pytest tests/unit
pytest -m integration
coverage run -m pytest && coverage report
ruff check .
ruff format --check .
pre-commit run --all-files
python manage.py check --settings=config.settings.development
python manage.py makemigrations --check --dry-run
```

Phase 1 database setup:

```bash
docker compose exec web python manage.py migrate
docker compose exec web python manage.py seed_permissions
docker compose exec web python manage.py createsuperuser
```

## Health endpoints

- `GET /health/live/`
- `GET /health/ready/`
- `GET /api/v1/health/`

Ready checks PostgreSQL and Redis and returns `503` if either dependency fails.

## Performance baseline

Run Locust against a running local stack:

```bash
locust -f tests/performance/locustfile.py --host=http://localhost
```

Record P50, P95, P99, error rate, concurrency, duration, hardware, and separate database/cache measurements. Do not claim the 30 ms target until real measurements demonstrate it.

## Troubleshooting

- If PostgreSQL or Redis is unavailable, inspect `docker compose ps` and `docker compose logs`.
- If MinIO initialization fails, confirm the credentials in `.env` and inspect `docker compose logs minio minio_init`.
- If Nginx returns `502`, confirm the web container health check and startup logs.
- If Django reports a missing secret key, set `DJANGO_SECRET_KEY`.
- Remove stale local state with `docker compose down -v`, then rebuild.
