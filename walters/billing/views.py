from django.utils import timezone
from rest_framework import status
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from walters.orders.models import Order

from .models import Invoice


class InvoiceView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, order_id):
        try:
            order = Order.objects.get(id=order_id)
        except Order.DoesNotExist:
            return Response(
                {"detail": "Order not found"}, status=status.HTTP_404_NOT_FOUND
            )

        if request.user.role == "customer" and order.customer != request.user:
            return Response(
                {"detail": "Not your order"}, status=status.HTTP_403_FORBIDDEN
            )

        total = sum(item.quantity * item.price_at_order for item in order.items.all())
        invoice, _ = Invoice.objects.get_or_create(
            order=order, defaults={"total_amount": total}
        )

        return Response(
            {
                "id": invoice.id,
                "order_id": order.id,
                "total_amount": str(invoice.total_amount),
                "status": invoice.status,
                "created_at": invoice.created_at,
                "paid_at": invoice.paid_at,
                "items": [
                    {
                        "name": item.menu_item.name,
                        "quantity": item.quantity,
                        "price": str(item.price_at_order),
                    }
                    for item in order.items.select_related("menu_item").all()
                ],
            },
        )


class PayInvoiceView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, order_id):
        try:
            order = Order.objects.get(id=order_id)
        except Order.DoesNotExist:
            return Response(
                {"detail": "Order not found"}, status=status.HTTP_404_NOT_FOUND
            )

        if request.user.role == "customer" and order.customer != request.user:
            return Response(
                {"detail": "Not your order"}, status=status.HTTP_403_FORBIDDEN
            )

        try:
            invoice = Invoice.objects.get(order=order)
        except Invoice.DoesNotExist:
            return Response(
                {"detail": "Invoice not found"}, status=status.HTTP_404_NOT_FOUND
            )

        if invoice.status == "paid":
            return Response(
                {"detail": "Invoice already paid"}, status=status.HTTP_400_BAD_REQUEST
            )

        invoice.status = "paid"
        invoice.paid_at = timezone.now()
        invoice.save()

        table = order.table
        table.status = "free"
        table.assigned_customer = None
        table.save()

        return Response(
            {"id": invoice.id, "status": invoice.status, "paid_at": invoice.paid_at}
        )
