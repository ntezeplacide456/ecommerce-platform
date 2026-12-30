from django.core.cache import cache
from django.db import connection
from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


def liveness(request):
    return JsonResponse({"status": "ok"})


def readiness(request):
    checks = {}
    status_code = 200

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        checks["postgresql"] = "ok"
    except Exception:
        checks["postgresql"] = "error"
        status_code = 503

    try:
        cache.set("__health_check__", "ok", timeout=5)
        checks["redis"] = "ok" if cache.get("__health_check__") == "ok" else "error"
        if checks["redis"] != "ok":
            status_code = 503
    except Exception:
        checks["redis"] = "error"
        status_code = 503

    return JsonResponse(
        {"status": "ready" if status_code == 200 else "degraded", "checks": checks},
        status=status_code,
    )


@api_view(["GET"])
@permission_classes([AllowAny])
def api_health(request):
    return Response({"status": "ok", "service": "ecommerce-platform"})
