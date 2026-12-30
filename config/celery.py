# import os

# from celery import Celery

# os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

# app = Celery("ecommerce_platform")
# app.config_from_object("django.conf:settings", namespace="CELERY")
# app.autodiscover_tasks()


# @app.task(name="common.health_check_task")
# def health_check_task() -> str:
#     return "ok"
import os

from celery import Celery

# Do NOT force a default here. Let DJANGO_SETTINGS_MODULE come from
# the environment (Docker, pytest-django, manage.py, etc.).
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

app = Celery("ecommerce_platform")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()


@app.task(name="common.health_check_task")
def health_check_task() -> str:
    return "ok"
