import logging

from channels.generic.websocket import AsyncJsonWebsocketConsumer

logger = logging.getLogger("channels.notifications")


class NotificationConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        user = self.scope.get("user")
        if not user or not user.is_authenticated:
            await self.close(code=4401)
            return
        self.group_name = f"user-notifications-{user.id}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def receive_json(self, content, **kwargs):
        await self.send_json({"type": "error", "message": "Client subscriptions are not accepted."})

    async def notification_event(self, event):
        await self.send_json(event["payload"])

    async def disconnect(self, code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)
