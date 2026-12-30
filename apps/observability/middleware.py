import logging
import time

logger = logging.getLogger("django.metrics")


class CatalogMetricsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        started = time.perf_counter()
        response = self.get_response(request)
        duration = time.perf_counter() - started
        route = (
            getattr(getattr(request, "resolver_match", None), "route", "unmatched") or "unmatched"
        )
        route = route.replace("<uuid:", "{").replace(">", "}")
        response["Server-Timing"] = f"app;dur={duration * 1000:.2f}"
        try:
            from apps.observability.views import HTTP_DURATION, HTTP_REQUESTS

            HTTP_REQUESTS.labels(request.method, route, str(response.status_code)).inc()
            HTTP_DURATION.labels(request.method, route).observe(duration)
        except Exception as exc:
            logger.warning("Unable to record HTTP metrics: %s", type(exc).__name__)
        return response
