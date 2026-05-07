from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.contrib.auth import get_user_model
from rest_framework import permissions
from rest_framework import status
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from walters.menu.models import MenuItem

from .models import Order
from .models import Table
from .serializers import OrderSerializer
from .serializers import TableSerializer

User = get_user_model()


class IsRole(permissions.BasePermission):
    def __init__(self, roles):
        self.roles = roles

    def __call__(self):
        return self

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role in self.roles
        )


class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all().prefetch_related("items")
    serializer_class = OrderSerializer

    def get_permissions(self):
        if self.action in ["create"]:
            return [IsRole(["customer"])()]
        if self.action in ["kitchen"]:
            return [IsRole(["kitchen_staff"])()]
        if self.action in ["waiter"]:
            return [IsRole(["waiter"])()]
        if self.action in ["update_status"]:
            return [IsRole(["kitchen_staff", "waiter"])()]
        return [permissions.IsAuthenticated()]

    def create(self, request, *args, **kwargs):
        table_id = request.data.get("table_id")
        items = request.data.get("items", [])
        special_requests = request.data.get("special_requests", "")

        try:
            table = Table.objects.get(id=table_id)
        except Table.DoesNotExist:
            return Response(
                {"detail": "Table not found"}, status=status.HTTP_400_BAD_REQUEST
            )

        if table.assigned_customer != request.user:
            return Response(
                {"detail": "Table not assigned to you"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if Order.objects.filter(
            customer=request.user, status__in=["pending", "preparing", "ready"]
        ).exists():
            return Response(
                {"detail": "You already have an active order"},
                status=status.HTTP_409_CONFLICT,
            )

        for item in items:
            mi = MenuItem.objects.get(id=item["menu_item_id"])
            if not mi.available:
                return Response(
                    {"detail": f"Item {mi.name} not available"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        items_data = [
            {
                "menu_item": MenuItem.objects.get(id=i["menu_item_id"]),
                "quantity": i["quantity"],
            }
            for i in items
        ]
        serializer = self.get_serializer(
            data={"table": table.id, "special_requests": special_requests}
        )
        serializer.context["items_data"] = items_data
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        order = serializer.instance

        layer = get_channel_layer()
        async_to_sync(layer.group_send)(
            "kitchen",
            {
                "type": "new.order",
                "order_id": order.id,
                "table_number": table.table_number,
                "items": [
                    {"name": i["menu_item"].name, "quantity": i["quantity"]}
                    for i in items_data
                ],
                "created_at": str(order.created_at),
            },
        )

        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def perform_create(self, serializer):
        serializer.save(customer=self.request.user)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.customer != request.user and request.user.role == "customer":
            return Response(
                {"detail": "Not your order"}, status=status.HTTP_403_FORBIDDEN
            )
        return super().retrieve(request, *args, **kwargs)

    @action(detail=True, methods=["patch"], url_path="status")
    def update_status(self, request, pk=None):
        order = self.get_object()
        new_status = request.data.get("status")
        if new_status not in ["preparing", "ready", "delivered"]:
            return Response(
                {"detail": "Invalid status transition"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        allowed = False
        user_role = request.user.role

        if (
            (
                order.status == "pending"
                and new_status == "preparing"
                and user_role == "kitchen_staff"
            )
            or (
                order.status == "preparing"
                and new_status == "ready"
                and user_role == "kitchen_staff"
            )
            or (
                order.status == "ready"
                and new_status == "delivered"
                and user_role == "waiter"
            )
        ):
            allowed = True

        if not allowed:
            return Response(
                {"detail": "Not authorized for this transition"},
                status=status.HTTP_403_FORBIDDEN,
            )

        order.status = new_status
        order.save()

        layer = get_channel_layer()
        async_to_sync(layer.group_send)(
            f"order_{order.id}",
            {
                "type": "order.update",
                "order_id": order.id,
                "status": order.status,
                "updated_at": str(order.updated_at),
            },
        )
        if new_status == "ready":
            async_to_sync(layer.group_send)(
                "waiter",
                {
                    "type": "order.ready",
                    "order_id": order.id,
                    "table_number": order.table.table_number,
                },
            )

        return Response(
            {"id": order.id, "status": order.status, "updated_at": order.updated_at}
        )

    @action(detail=False, methods=["get"])
    def kitchen(self, request):
        orders = Order.objects.filter(status__in=["pending", "preparing"]).order_by(
            "created_at"
        )
        return Response(self.get_serializer(orders, many=True).data)

    @action(detail=False, methods=["get"])
    def waiter(self, request):
        orders = Order.objects.filter(status="ready")
        return Response(self.get_serializer(orders, many=True).data)


class TableViewSet(viewsets.ModelViewSet):
    queryset = Table.objects.all()
    serializer_class = TableSerializer
    pagination_class = None

    def get_permissions(self):
        if self.action == "my_table":
            return [permissions.IsAuthenticated()]
        return [IsRole(["waiter", "manager"])()]

    @action(detail=False, methods=["get"], url_path="my")
    def my_table(self, request):
        table = Table.objects.filter(assigned_customer=request.user).first()
        if not table:
            return Response({"table": None})
        return Response({"table": self.get_serializer(table).data})

    @action(detail=True, methods=["post"], url_path="assign")
    def assign(self, request, pk=None):
        table = self.get_object()
        if table.status != "free":
            return Response(
                {"detail": "Table is not free"}, status=status.HTTP_400_BAD_REQUEST
            )

        username = request.data.get("username")
        customer_id = request.data.get("customer_id")
        try:
            if username:
                customer = User.objects.get(username=username)
            else:
                customer = User.objects.get(id=customer_id)
        except User.DoesNotExist:
            return Response(
                {"detail": "Customer not found"}, status=status.HTTP_400_BAD_REQUEST
            )

        table.assigned_customer = customer
        table.status = "occupied"
        table.save()
        return Response(self.get_serializer(table).data)
