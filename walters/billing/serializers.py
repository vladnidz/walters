from rest_framework import serializers

from walters.billing.models import Invoice


class InvoiceSerializer(serializers.ModelSerializer):
    order_id = serializers.IntegerField(source="order.id", read_only=True)
    table_number = serializers.IntegerField(source="table.table_number", read_only=True)
    items = serializers.SerializerMethodField()

    class Meta:
        model = Invoice
        fields = [
            "id",
            "order_id",
            "table_number",
            "items",
            "total_amount",
            "payment_status",
            "created_at",
            "paid_at",
        ]

    def get_items(self, obj):
        return [
            {
                "name": item.menu_item.name,
                "quantity": item.quantity,
                "price_at_order": item.price_at_order,
                "subtotal": item.price_at_order * item.quantity,
            }
            for item in obj.order.items.select_related("menu_item")
        ]
