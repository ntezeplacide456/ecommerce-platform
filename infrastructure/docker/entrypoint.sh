#!/bin/sh
set -eu

python infrastructure/docker/wait_for_services.py

if [ "${1:-}" = "daphne" ]; then
    python manage.py migrate --noinput
    python manage.py collectstatic --noinput
    exec daphne -b 0.0.0.0 -p 8000 config.asgi:application
fi

if [ "${1:-}" = "celery" ]; then
    shift
    exec celery -A config worker --loglevel="${CELERY_LOG_LEVEL:-INFO}" --concurrency="${CELERY_WORKER_CONCURRENCY:-4}" "$@"
fi

exec "$@"
