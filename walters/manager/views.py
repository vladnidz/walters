from datetime import timedelta
from decimal import Decimal

from django.db.models import Count
from django.db.models import DecimalField
from django.db.models import ExpressionWrapper
from django.db.models import F
from django.db.models import Sum
from django.db.models.functions import ExtractHour
from django.db.models.functions import TruncDate
from django.utils import timezone
from rest_framework import permissions
from rest_framework import serializers
from rest_framework import status
from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from walters.billing.models import Invoice
from walters.menu.models import PricingRule
from walters.orders.models import Order
from walters.orders.models import OrderItem


class PricingRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = PricingRule
        fields = [
            "id",
            "demand_threshold",
            "multiplier",
            "time_start",
            "time_end",
            "created_by",
            "created_at",
        ]
        read_only_fields = ["id", "created_by", "created_at"]


class AnalyticsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != "manager":
            return Response(
                {"detail": "Only managers can view analytics"},
                status=status.HTTP_403_FORBIDDEN,
            )

        period = request.query_params.get("period", "day")
        days = {"day": 1, "week": 7, "month": 30}.get(period, 1)
        since = timezone.now() - timedelta(days=days)

        paid_invoices = Invoice.objects.filter(
            payment_status="paid",
            created_at__gte=since,
        )
        revenue_by_day = (
            paid_invoices.annotate(day=TruncDate("created_at"))
            .values("day")
            .annotate(amount=Sum("total_amount"))
            .order_by("day")
        )

        top_dishes = (
            OrderItem.objects.filter(order__created_at__gte=since)
            .values(menu_item_id=F("menu_item__id"), name=F("menu_item__name"))
            .annotate(
                order_count=Sum("quantity"),
                revenue=Sum(
                    ExpressionWrapper(
                        F("quantity") * F("price_at_order"),
                        output_field=DecimalField(max_digits=12, decimal_places=2),
                    )
                ),
            )
            .order_by("-order_count")[:10]
        )

        peak_hours = (
            Order.objects.filter(created_at__gte=since)
            .annotate(hour=ExtractHour("created_at"))
            .values("hour")
            .annotate(order_count=Count("id"))
            .order_by("hour")
        )

        delivered_orders = Order.objects.filter(
            status="delivered", updated_at__isnull=False
        )
        if delivered_orders.exists():
            total_seconds = sum(
                (order.updated_at - order.created_at).total_seconds()
                for order in delivered_orders
            )
            avg_turnover_minutes = total_seconds / delivered_orders.count() / 60
        else:
            avg_turnover_minutes = 0

        payload = {
            "revenue": {
                "total": float(
                    sum((item.total_amount for item in paid_invoices), Decimal("0"))
                    or 0
                ),
                "by_day": [
                    {"date": str(item["day"]), "amount": float(item["amount"] or 0)}
                    for item in revenue_by_day
                ],
            },
            "top_dishes": [
                {
                    "menu_item_id": item["menu_item_id"],
                    "name": item["name"],
                    "order_count": item["order_count"],
                    "revenue": float(item["revenue"] or 0),
                }
                for item in top_dishes
            ],
            "peak_hours": [
                {"hour": item["hour"], "order_count": item["order_count"]}
                for item in peak_hours
            ],
            "table_turnover": {
                "avg_minutes_per_table": float(avg_turnover_minutes or 0),
            },
        }
        return Response(payload)


class PricingRuleViewSet(viewsets.ModelViewSet):
    serializer_class = PricingRuleSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = PricingRule.objects.all()

    def list(self, request, *args, **kwargs):
        if request.user.role != "manager":
            return Response(
                {"detail": "Only managers can manage pricing rules"},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().list(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        if request.user.role != "manager":
            return Response(
                {"detail": "Only managers can manage pricing rules"},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().create(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        if request.user.role != "manager":
            return Response(
                {"detail": "Only managers can manage pricing rules"},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().destroy(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
