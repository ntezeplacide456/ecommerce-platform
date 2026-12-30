from django.http import HttpResponse
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.authorization.permissions import PlatformPermission

try:
    from prometheus_client import CollectorRegistry, Counter, Histogram, generate_latest
except ImportError:
    CollectorRegistry = None


if CollectorRegistry:
    METRIC_REGISTRY = CollectorRegistry()
    HTTP_REQUESTS = Counter(
        "ecommerce_http_requests_total",
        "HTTP requests",
        ["method", "route", "status"],
        registry=METRIC_REGISTRY,
    )
    HTTP_DURATION = Histogram(
        "ecommerce_http_request_duration_seconds",
        "HTTP request duration",
        ["method", "route"],
        registry=METRIC_REGISTRY,
    )


class MetricsView(APIView):
    permission_classes = [IsAuthenticated, PlatformPermission]
    required_permission = "platform.metrics.view"

    def get(self, request):
        if CollectorRegistry is None:
            return HttpResponse("# prometheus client unavailable\n", content_type="text/plain")
        return HttpResponse(generate_latest(METRIC_REGISTRY), content_type="text/plain")
