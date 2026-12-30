from django.contrib.auth import get_user_model
from rest_framework_simplejwt.authentication import JWTAuthentication


class JWTWebSocketMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "websocket":
            authorization = next(
                (
                    value.decode("ascii")
                    for key, value in scope.get("headers", [])
                    if key.lower() == b"authorization"
                ),
                None,
            )
            if authorization:
                try:
                    validated = JWTAuthentication().get_validated_token(
                        authorization.removeprefix("Bearer ").strip()
                    )
                    scope["user"] = await self.get_user(validated)
                except Exception:
                    scope["user"] = None
        return await self.app(scope, receive, send)

    @staticmethod
    async def get_user(validated_token):
        from asgiref.sync import sync_to_async

        user_id = validated_token.get("user_id")
        if not user_id:
            return None
        return await sync_to_async(
            get_user_model().objects.filter(pk=user_id, is_active=True).first
        )()
