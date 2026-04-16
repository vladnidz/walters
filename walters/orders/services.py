from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from walters.orders.models import OrderStatus
from walters.orders.models import TableStatus


def ws_send(group_name: str, event_type: str, payload: dict):
    layer = get_channel_layer()
    if layer is None:
        return
    async_to_sync(layer.group_send)(
        group_name,
        {
            "type": "dispatch.event",
            "event_type": event_type,
            "payload": payload,
        },
    )


def create_invoice_if_needed(order):
    try:
        from walters.billing.models import Invoice
        from walters.billing.models import PaymentStatus
    except Exception:
        return None

    if order.status != OrderStatus.DELIVERED:
        return None

    invoice, _ = Invoice.objects.get_or_create(
        order=order,
        defaults={
            "table": order.table,
            "total_amount": sum(
                item.price_at_order * item.quantity for item in order.items.all()
            ),
            "payment_status": PaymentStatus.PENDING,
        },
    )
    return invoice


def mark_table_awaiting_if_fully_delivered(order):
    has_undelivered = order.table.orders.exclude(status=OrderStatus.DELIVERED).exists()
    if not has_undelivered:
        order.table.status = TableStatus.AWAITING_DELIVERY
        order.table.save(update_fields=["status", "updated_at"])
