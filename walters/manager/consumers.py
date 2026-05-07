import json
from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import AnonymousUser
from rest_framework.authtoken.models import Token

from .simulation import SIMULATION_GROUP


class SimulationConsumer(AsyncWebsocketConsumer):
    GROUP = SIMULATION_GROUP

    async def connect(self):
        user = await self._get_user()
        if not user.is_authenticated or user.role != "manager":
            await self.close(code=4403)
            return

        await self.channel_layer.group_add(self.GROUP, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.GROUP, self.channel_name)

    async def simulation_update(self, event):
        await self.send(text_data=json.dumps(event["data"]))

    async def _get_user(self):
        user = self.scope.get("user")
        if user and user.is_authenticated:
            return user

        query = parse_qs(self.scope.get("query_string", b"").decode())
        token = query.get("token", [""])[0]
        if not token:
            return AnonymousUser()

        return await _get_user_from_token(token)


@database_sync_to_async
def _get_user_from_token(token):
    try:
        return Token.objects.select_related("user").get(key=token).user
    except Token.DoesNotExist:
        return AnonymousUser()
