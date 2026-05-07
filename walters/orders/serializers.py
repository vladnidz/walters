from rest_framework import serializers

from .models import Order
from .models import OrderItem
from .models import Table


class OrderItemSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()

    def get_name(self, obj):
        return obj.menu_item.name

    class Meta:
        model = OrderItem
        fields = ["menu_item", "name", "quantity", "price_at_order"]
        read_only_fields = ["price_at_order"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, required=False)
    table_number = serializers.SerializerMethodField()

    def get_table_number(self, obj):
        return obj.table.table_number if obj.table else None

    class Meta:
        model = Order
        fields = [
            "id",
            "table",
            "table_number",
            "customer",
            "status",
            "special_requests",
            "items",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["customer", "status", "created_at", "updated_at"]

    def create(self, validated_data):
        items_data = self.context.get("items_data", [])
        order = Order.objects.create(**validated_data)
        for item_data in items_data:
            menu_item = item_data["menu_item"]
            # Price is finalized here!
            OrderItem.objects.create(
                order=order,
                menu_item=menu_item,
                quantity=item_data["quantity"],
                price_at_order=menu_item.price,
            )
        return order

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["total_price"] = sum(
            item.quantity * item.price_at_order for item in instance.items.all()
        )
        return data


class TableSerializer(serializers.ModelSerializer):
    class Meta:
        model = Table
        fields = ["id", "table_number", "status", "assigned_customer"]
        read_only_fields = ["status"]
