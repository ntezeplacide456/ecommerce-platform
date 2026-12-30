"""
ASGI config for config project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/asgi/
"""

import os

from channels.auth import AuthMiddlewareStack
from channels.routing import ProtocolTypeRouter, URLRouter
from django.conf import settings
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

django_asgi_app = get_asgi_application()

import config.routing  # noqa: E402
from apps.realtime.middleware import JWTWebSocketMiddleware  # noqa: E402


class NotificationOriginMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "websocket" and scope["path"] == "/ws/notifications/":
            origin_headers = [
                value.decode("latin-1")
                for key, value in scope.get("headers", [])
                if key.lower() == b"origin"
            ]
            if origin_headers:
                allowed = settings.CORS_ALLOWED_ORIGINS
                if origin_headers[0] not in allowed:
                    await send({"type": "websocket.close", "code": 4403})
                    return
        await self.app(scope, receive, send)


application = ProtocolTypeRouter(
    {
        "http": django_asgi_app,
        "websocket": NotificationOriginMiddleware(
            JWTWebSocketMiddleware(
                AuthMiddlewareStack(URLRouter(config.routing.websocket_urlpatterns))
            )
        ),
    }
)
