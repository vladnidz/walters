from django.urls import path  # noqa: F401

# WebSocket consumers will be implemented by Participant 2
# Expected routes:
#   /ws/orders/{order_id}/  → OrderConsumer
#   /ws/kitchen/            → KitchenConsumer
#   /ws/waiter/             → WaiterConsumer

websocket_urlpatterns = []
