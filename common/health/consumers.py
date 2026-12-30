import logging

from channels.generic.websocket import AsyncJsonWebsocketConsumer

logger = logging.getLogger("channels.health")


class HealthConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        await self.accept()

    async def receive_json(self, content, **kwargs):
        if content.get("type") == "ping":
            await self.send_json({"type": "pong"})
        else:
            await self.send_json({"type": "error", "message": "unsupported message"})

    async def disconnect(self, code):
        logger.debug("Health WebSocket disconnected with code %s", code)
