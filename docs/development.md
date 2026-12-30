# Development workflow

## Start the stack

```bash
cp .env.example .env
docker compose up --build
```

Docker Compose waits for PostgreSQL and Redis through health checks, starts Django through Daphne, starts Celery, initializes a MinIO bucket, and proxies traffic through Nginx.

## Local services

| Service | Local address |
|---|---|
| Application | http://localhost |
| PostgreSQL | 127.0.0.1:5432 |
| Redis | 127.0.0.1:6379 |
| MinIO API | 127.0.0.1:9000 |
| MinIO console | 127.0.0.1:9001 |

## Quality workflow

```bash
pre-commit install
ruff format .
ruff check .
pytest
python manage.py makemigrations --check --dry-run
```

## Phase 1 setup

```bash
python manage.py migrate
python manage.py seed_permissions
python manage.py createsuperuser
```

Do not give every staff account a platform role. Assign platform roles only to explicitly authorized records.

## Redis workloads

Redis databases are logical Phase 0 separation:

- DB 1: Django cache
- DB 2: Celery broker
- DB 3: Celery results
- DB 4: Channels
- DB 11: test cache

Production deployments should isolate Redis workloads or clusters according to failure, sizing, and security requirements.

## Scheduled work

Celery Beat is optional and not enabled in Phase 0. It can be added for later promotion scheduling, with Beat metadata outside Redis or in a durable scheduler.
