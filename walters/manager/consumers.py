import json

from channels.generic.websocket import AsyncWebsocketConsumer


class SimulationConsumer(AsyncWebsocketConsumer):
    GROUP = "simulation"

    async def connect(self):
        await self.channel_layer.group_add(self.GROUP, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.GROUP, self.channel_name)

    async def simulation_update(self, event):
        await self.send(text_data=json.dumps(event["data"]))
