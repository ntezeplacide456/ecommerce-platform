import pytest
from django.core.cache import cache
from django.db import connection


@pytest.mark.integration
@pytest.mark.django_db
def test_postgresql_connectivity():
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        assert cursor.fetchone() == (1,)


@pytest.mark.integration
def test_redis_connectivity():
    cache.set("pytest:redis:health", "ok", timeout=5)
    assert cache.get("pytest:redis:health") == "ok"
