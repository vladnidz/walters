import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

from walters.orders.models import Order


class WebSocketAuthError(Exception):
    pass


class BaseConsumer(AsyncWebsocketConsumer):
    group_name = ""
    allowed_roles: tuple[str, ...] = ()

    async def _authorize(self):
        user = self.scope.get("user")
        if user is None or not user.is_authenticated:
            raise WebSocketAuthError
        if self.allowed_roles and user.role not in self.allowed_roles:
            raise WebSocketAuthError
        return user

    async def connect(self):
        try:
            await self._authorize()
        except WebSocketAuthError:
            await self.close(code=4401)
            return
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def dispatch_event(self, event):
        payload = {
            "type": event["event_type"],
            **event["payload"],
        }
        await self.send(text_data=json.dumps(payload))


class OrderConsumer(BaseConsumer):
    @database_sync_to_async
    def _user_can_access_order(self):
        user = self.scope.get("user")
        order_id = self.scope["url_route"]["kwargs"]["order_id"]
        if user.role in {"waiter", "kitchen_staff", "manager"}:
            return True
        return Order.objects.filter(id=order_id, customer_id=user.id).exists()

    async def connect(self):
        self.allowed_roles = ("customer", "waiter", "kitchen_staff", "manager")
        self.group_name = f"order_{self.scope['url_route']['kwargs']['order_id']}"
        try:
            user = await self._authorize()
            if user.role == "customer" and not await self._user_can_access_order():
                raise WebSocketAuthError
        except WebSocketAuthError:
            await self.close(code=4403)
            return
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()


class KitchenConsumer(BaseConsumer):
    group_name = "kitchen"
    allowed_roles = ("kitchen_staff", "manager")


class WaiterConsumer(BaseConsumer):
    group_name = "waiter"
    allowed_roles = ("waiter", "manager")
