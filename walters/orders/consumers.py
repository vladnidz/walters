import json

from channels.generic.websocket import AsyncWebsocketConsumer


class OrderConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.order_id = self.scope["url_route"]["kwargs"]["order_id"]
        self.group_name = f"order_{self.order_id}"

        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name,
        )
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name,
        )

    # Receive message from room group
    async def order_update(self, event):
        await self.send(
            text_data=json.dumps(
                {
                    "type": "order_status_update",
                    "order_id": event["order_id"],
                    "status": event["status"],
                    "updated_at": event["updated_at"],
                }
            )
        )


class KitchenConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.group_name = "kitchen"

        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name,
        )
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name,
        )

    async def new_order(self, event):
        await self.send(
            text_data=json.dumps(
                {
                    "type": "new_order",
                    "order_id": event["order_id"],
                    "table_number": event["table_number"],
                    "items": event["items"],
                    "created_at": event["created_at"],
                }
            )
        )

    async def order_cancelled(self, event):
        await self.send(
            text_data=json.dumps(
                {
                    "type": "order_cancelled",
                    "order_id": event["order_id"],
                }
            )
        )


class WaiterConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.group_name = "waiter"

        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name,
        )
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name,
        )

    async def order_ready(self, event):
        await self.send(
            text_data=json.dumps(
                {
                    "type": "order_ready",
                    "order_id": event["order_id"],
                    "table_number": event["table_number"],
                }
            )
        )
