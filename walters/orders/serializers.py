from django.db import transaction
from rest_framework import serializers

from walters.menu.models import MenuItem
from walters.orders.models import Order
from walters.orders.models import OrderItem
from walters.orders.models import OrderStatus
from walters.orders.models import Table


class OrderItemCreateSerializer(serializers.Serializer):
    menu_item_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1)


class OrderItemSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="menu_item.name", read_only=True)
    subtotal = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = ["id", "menu_item", "name", "quantity", "price_at_order", "subtotal"]

    def get_subtotal(self, obj):
        return obj.price_at_order * obj.quantity


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    total_price = serializers.SerializerMethodField()
    table_number = serializers.IntegerField(source="table.table_number", read_only=True)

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
            "total_price",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["customer", "status", "created_at", "updated_at"]

    def get_total_price(self, obj):
        return sum(item.quantity * item.price_at_order for item in obj.items.all())


class OrderCreateSerializer(serializers.Serializer):
    table_id = serializers.IntegerField()
    items = OrderItemCreateSerializer(many=True)
    special_requests = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        request = self.context["request"]
        table = Table.objects.filter(id=attrs["table_id"]).first()
        if table is None or table.assigned_customer_id != request.user.id:
            raise serializers.ValidationError({"detail": "Table not assigned to you"})

        if (
            Order.objects.filter(customer=request.user)
            .exclude(status=OrderStatus.DELIVERED)
            .exists()
        ):
            raise serializers.ValidationError(
                {"detail": "You already have an active order"}
            )

        menu_item_ids = [item["menu_item_id"] for item in attrs["items"]]
        menu_items = {
            item.id: item for item in MenuItem.objects.filter(id__in=menu_item_ids)
        }

        for item in attrs["items"]:
            menu_item = menu_items.get(item["menu_item_id"])
            if menu_item is None or not menu_item.available:
                item_name = menu_item.name if menu_item else item["menu_item_id"]
                raise serializers.ValidationError(
                    {"detail": f"Item {item_name} not available"}
                )

        attrs["table"] = table
        attrs["menu_items"] = menu_items
        return attrs

    def create(self, validated_data):
        request = self.context["request"]
        with transaction.atomic():
            order = Order.objects.create(
                table=validated_data["table"],
                customer=request.user,
                special_requests=validated_data.get("special_requests", ""),
            )

            for item in validated_data["items"]:
                menu_item = validated_data["menu_items"][item["menu_item_id"]]
                OrderItem.objects.create(
                    order=order,
                    menu_item=menu_item,
                    quantity=item["quantity"],
                    price_at_order=menu_item.price,
                )
                menu_item.popularity += item["quantity"]
                menu_item.save(update_fields=["popularity", "updated_at"])

            order.table.status = "occupied"
            order.table.save(update_fields=["status", "updated_at"])
        return order


class OrderStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=OrderStatus.choices)


class TableSerializer(serializers.ModelSerializer):
    class Meta:
        model = Table
        fields = ["id", "table_number", "status", "assigned_customer"]


class TableAssignSerializer(serializers.Serializer):
    customer_id = serializers.IntegerField()
