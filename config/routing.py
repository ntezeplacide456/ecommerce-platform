from django.urls import re_path

from apps.notifications.consumers import NotificationConsumer
from apps.realtime.consumers import BusinessCatalogConsumer
from common.health.consumers import HealthConsumer

websocket_urlpatterns = [
    re_path(r"^ws/health/$", HealthConsumer.as_asgi()),
    re_path(r"^ws/notifications/$", NotificationConsumer.as_asgi()),
    re_path(
        r"^ws/businesses/(?P<business_id>[^/]+)/(?P<event_type>inventory|catalog)/$",
        BusinessCatalogConsumer.as_asgi(),
    ),
]
