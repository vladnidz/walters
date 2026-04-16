from decimal import Decimal

from django.utils import timezone
from rest_framework import permissions
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from walters.billing.models import Invoice
from walters.billing.models import PaymentStatus
from walters.billing.serializers import InvoiceSerializer
from walters.orders.models import Order


def ensure_invoice_for_order(order: Order):
    if order.status != "delivered":
        return None
    invoice, _ = Invoice.objects.get_or_create(
        order=order,
        defaults={
            "table": order.table,
            "total_amount": sum(
                (item.price_at_order * item.quantity for item in order.items.all()),
                Decimal("0"),
            ),
            "payment_status": PaymentStatus.PENDING,
        },
    )
    return invoice


class InvoiceDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, order_id):
        order = (
            Order.objects.select_related("table", "customer")
            .prefetch_related("items__menu_item")
            .filter(id=order_id)
            .first()
        )
        if order is None:
            return Response({"detail": "Not found"}, status=status.HTTP_404_NOT_FOUND)
        if request.user.role == "customer" and order.customer_id != request.user.id:
            return Response(
                {"detail": "Not your order"}, status=status.HTTP_403_FORBIDDEN
            )

        invoice = (
            Invoice.objects.select_related("order", "table")
            .prefetch_related("order__items__menu_item")
            .filter(order_id=order_id)
            .first()
        )
        if invoice is None:
            invoice = ensure_invoice_for_order(order)
        if invoice is None:
            return Response({"detail": "Not found"}, status=status.HTTP_404_NOT_FOUND)

        return Response(InvoiceSerializer(invoice).data)


class InvoicePayView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, order_id):
        if request.user.role != "customer":
            return Response(
                {"detail": "Only customers can pay invoices"},
                status=status.HTTP_403_FORBIDDEN,
            )

        order = (
            Order.objects.select_related("table", "customer")
            .prefetch_related("items__menu_item")
            .filter(id=order_id)
            .first()
        )
        if order is None:
            return Response({"detail": "Not found"}, status=status.HTTP_404_NOT_FOUND)
        if order.customer_id != request.user.id:
            return Response(
                {"detail": "Not your order"}, status=status.HTTP_403_FORBIDDEN
            )
        if order.status != "delivered":
            return Response(
                {"detail": "Order not fully delivered"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        invoice = Invoice.objects.filter(order_id=order_id).first()
        if invoice is None:
            invoice = ensure_invoice_for_order(order)
        if invoice is None:
            return Response({"detail": "Not found"}, status=status.HTTP_404_NOT_FOUND)
        if invoice.payment_status == PaymentStatus.PAID:
            return Response({"detail": "Already paid"}, status=status.HTTP_409_CONFLICT)

        invoice.payment_status = PaymentStatus.PAID
        invoice.paid_at = timezone.now()
        invoice.save(update_fields=["payment_status", "paid_at"])

        order.table.status = "free"
        order.table.assigned_customer = None
        order.table.save(update_fields=["status", "assigned_customer", "updated_at"])

        return Response(InvoiceSerializer(invoice).data)


class ManagerInvoiceListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != "manager":
            return Response(
                {"detail": "Only managers can view invoices"},
                status=status.HTTP_403_FORBIDDEN,
            )

        queryset = Invoice.objects.select_related("order", "table")
        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")
        table_id = request.query_params.get("table_id")
        if date_from:
            queryset = queryset.filter(created_at__date__gte=date_from)
        if date_to:
            queryset = queryset.filter(created_at__date__lte=date_to)
        if table_id:
            queryset = queryset.filter(table_id=table_id)
        return Response(InvoiceSerializer(queryset, many=True).data)
