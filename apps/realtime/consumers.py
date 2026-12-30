from asgiref.sync import sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from apps.authorization.services import has_business_permission
from apps.businesses.models import Business


class BusinessCatalogConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        user = self.scope.get("user")
        if not user or not user.is_authenticated:
            await self.close(code=4401)
            return
        business_id = self.scope["url_route"]["kwargs"]["business_id"]
        event_type = self.scope["url_route"]["kwargs"].get("event_type")
        required_permission = "inventory.view" if event_type == "inventory" else "product.view"
        authorized = await sync_to_async(has_business_permission)(
            user,
            await sync_to_async(Business.objects.filter(pk=business_id).first)(),
            required_permission,
        )
        if not authorized:
            await self.close(code=4403)
            return
        self.group_name = f"business-{event_type}-{business_id}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def receive_json(self, content, **kwargs):
        await self.send_json({"type": "error", "message": "Client subscriptions are not accepted."})

    async def catalog_event(self, event):
        await self.send_json(event["payload"])

    async def disconnect(self, code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)
