from django.urls import re_path

from walters.manager.consumers import SimulationConsumer

from . import consumers

websocket_urlpatterns = [
    re_path(r"ws/orders/(?P<order_id>\w+)/$", consumers.OrderConsumer.as_asgi()),
    re_path(r"ws/kitchen/$", consumers.KitchenConsumer.as_asgi()),
    re_path(r"ws/waiter/$", consumers.WaiterConsumer.as_asgi()),
    re_path(r"ws/simulation/$", SimulationConsumer.as_asgi()),
]
