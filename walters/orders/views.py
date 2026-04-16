from http import HTTPStatus

from rest_framework import permissions
from rest_framework import status
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from walters.orders.models import Order
from walters.orders.models import OrderStatus
from walters.orders.models import Table
from walters.orders.models import TableStatus
from walters.orders.serializers import OrderCreateSerializer
from walters.orders.serializers import OrderSerializer
from walters.orders.serializers import OrderStatusSerializer
from walters.orders.serializers import TableAssignSerializer
from walters.orders.serializers import TableSerializer
from walters.orders.services import create_invoice_if_needed
from walters.orders.services import mark_table_awaiting_if_fully_delivered
from walters.orders.services import ws_send


class IsRole(permissions.BasePermission):
    roles: tuple[str, ...] = ()

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in self.roles
        )


class IsCustomer(IsRole):
    roles = ("customer",)


class IsKitchen(IsRole):
    roles = ("kitchen_staff",)


class IsWaiter(IsRole):
    roles = ("waiter",)


class IsWaiterOrManager(IsRole):
    roles = ("waiter", "manager")


class IsKitchenOrWaiter(IsRole):
    roles = ("kitchen_staff", "waiter")


class OrderViewSet(viewsets.GenericViewSet):
    queryset = Order.objects.select_related("table", "customer").prefetch_related(
        "items__menu_item"
    )
    serializer_class = OrderSerializer

    def get_permissions(self):
        if self.action == "create":
            return [IsCustomer()]
        if self.action == "kitchen":
            return [IsKitchen()]
        if self.action == "waiter":
            return [IsWaiter()]
        if self.action == "update_status":
            return [IsKitchenOrWaiter()]
        return [permissions.IsAuthenticated()]

    def get_serializer_class(self):
        if self.action == "create":
            return OrderCreateSerializer
        if self.action == "update_status":
            return OrderStatusSerializer
        return OrderSerializer

    def create(self, request):
        serializer = self.get_serializer(
            data=request.data, context={"request": request}
        )
        if not serializer.is_valid():
            detail = serializer.errors.get("detail")
            if detail and detail[0] == "You already have an active order":
                return Response({"detail": detail[0]}, status=HTTPStatus.CONFLICT)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        order = serializer.save()
        order_data = OrderSerializer(order).data

        ws_send(
            "kitchen",
            "new_order",
            {
                "order_id": order.id,
                "table_number": order.table.table_number,
                "items": order_data["items"],
                "created_at": order.created_at.isoformat(),
            },
        )
        ws_send(
            f"order_{order.id}",
            "order_status_update",
            {
                "order_id": order.id,
                "status": order.status,
                "updated_at": order.updated_at.isoformat(),
            },
        )
        ws_send(
            "kitchen",
            "order_status_update",
            {
                "order_id": order.id,
                "status": order.status,
                "updated_at": order.updated_at.isoformat(),
            },
        )
        ws_send(
            "waiter",
            "order_status_update",
            {
                "order_id": order.id,
                "status": order.status,
                "updated_at": order.updated_at.isoformat(),
            },
        )

        return Response(order_data, status=status.HTTP_201_CREATED)

    def retrieve(self, request, pk=None):
        order = self.get_object()
        if request.user.role == "customer" and order.customer_id != request.user.id:
            return Response(
                {"detail": "Not your order"}, status=status.HTTP_403_FORBIDDEN
            )
        return Response(OrderSerializer(order).data)

    @action(detail=True, methods=["patch"], url_path="status")
    def update_status(self, request, pk=None):
        order = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data["status"]

        transition_matrix = {
            OrderStatus.PENDING: (OrderStatus.PREPARING, "kitchen_staff"),
            OrderStatus.PREPARING: (OrderStatus.READY, "kitchen_staff"),
            OrderStatus.READY: (OrderStatus.DELIVERED, "waiter"),
        }
        transition = transition_matrix.get(order.status)
        if transition is None or transition[0] != new_status:
            return Response(
                {"detail": "Invalid status transition"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if request.user.role != transition[1]:
            return Response(
                {"detail": "Not authorized for this transition"},
                status=status.HTTP_403_FORBIDDEN,
            )

        order.status = new_status
        order.save(update_fields=["status", "updated_at"])

        ws_send(
            f"order_{order.id}",
            "order_status_update",
            {
                "order_id": order.id,
                "status": order.status,
                "updated_at": order.updated_at.isoformat(),
            },
        )

        if new_status == OrderStatus.READY:
            ws_send(
                "waiter",
                "order_ready",
                {
                    "order_id": order.id,
                    "table_number": order.table.table_number,
                },
            )
        if new_status == OrderStatus.DELIVERED:
            mark_table_awaiting_if_fully_delivered(order)
            create_invoice_if_needed(order)

        return Response(
            {
                "id": order.id,
                "status": order.status,
                "updated_at": order.updated_at,
            }
        )

    @action(detail=False, methods=["get"], url_path="kitchen")
    def kitchen(self, request):
        orders = self.queryset.filter(
            status__in=[OrderStatus.PENDING, OrderStatus.PREPARING]
        ).order_by("created_at")
        return Response(OrderSerializer(orders, many=True).data)

    @action(detail=False, methods=["get"], url_path="waiter")
    def waiter(self, request):
        orders = self.queryset.filter(status=OrderStatus.READY)
        return Response(OrderSerializer(orders, many=True).data)


class TableViewSet(viewsets.GenericViewSet):
    queryset = Table.objects.all()
    serializer_class = TableSerializer

    def get_permissions(self):
        if self.action == "assign":
            return [IsWaiter()]
        return [IsWaiterOrManager()]

    def list(self, request):
        return Response(TableSerializer(self.queryset.all(), many=True).data)

    @action(detail=True, methods=["post"], url_path="assign")
    def assign(self, request, pk=None):
        table = self.get_object()
        if table.status != TableStatus.FREE:
            return Response(
                {"detail": "Table is not free"}, status=status.HTTP_400_BAD_REQUEST
            )

        serializer = TableAssignSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        table.assigned_customer_id = serializer.validated_data["customer_id"]
        table.status = TableStatus.OCCUPIED
        table.save(update_fields=["assigned_customer", "status", "updated_at"])
        return Response(TableSerializer(table).data)
