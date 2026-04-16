import json

from channels.generic.websocket import AsyncWebsocketConsumer


class BaseConsumer(AsyncWebsocketConsumer):
    group_name = ""

    async def connect(self):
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
    async def connect(self):
        self.group_name = f"order_{self.scope['url_route']['kwargs']['order_id']}"
        await super().connect()


class KitchenConsumer(BaseConsumer):
    group_name = "kitchen"


class WaiterConsumer(BaseConsumer):
    group_name = "waiter"
