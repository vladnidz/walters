from datetime import timedelta

from celery.result import AsyncResult
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db.models import Count
from django.db.models import Sum
from django.db.models.functions import TruncDate
from django.db.models.functions import TruncHour
from django.utils import timezone
from rest_framework import status
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from walters.billing.models import Invoice
from walters.menu.models import PricingRule
from walters.orders.models import Order
from walters.orders.models import OrderItem
from walters.users.permissions import IsManager

from .simulation import SIMULATION_TASK_ID_KEY
from .simulation import ensure_default_pricing_rules
from .simulation import get_live_data
from .simulation import reset_demo_data
from .tasks import run_demo_simulation

User = get_user_model()


class AnalyticsView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated, IsManager]

    def get(self, request):
        period = request.query_params.get("period", "day")
        now = timezone.now()

        if period == "week":
            start = now - timedelta(weeks=1)
        elif period == "month":
            start = now - timedelta(days=30)
        else:
            start = now - timedelta(days=1)

        orders = Order.objects.filter(created_at__gte=start)
        revenue_total = (
            Invoice.objects.filter(created_at__gte=start, status="paid").aggregate(
                total=Sum("total_amount"),
            )["total"]
            or 0
        )

        revenue_by_day = list(
            Invoice.objects.filter(created_at__gte=start, status="paid")
            .annotate(date=TruncDate("created_at"))
            .values("date")
            .annotate(amount=Sum("total_amount"))
            .order_by("date")
            .values("date", "amount"),
        )

        top_dishes = [
            {"name": d["menu_item__name"], "order_count": d["order_count"]}
            for d in OrderItem.objects.filter(order__created_at__gte=start)
            .values("menu_item__name")
            .annotate(order_count=Count("id"))
            .order_by("-order_count")[:10]
        ]

        peak_hours = list(
            orders.annotate(hour=TruncHour("created_at"))
            .values("hour")
            .annotate(order_count=Count("id"))
            .order_by("hour"),
        )
        peak_hours = [
            {"hour": d["hour"].hour, "order_count": d["order_count"]}
            for d in peak_hours
        ]

        return Response(
            {
                "period": period,
                "total_orders": orders.count(),
                "revenue": {
                    "total": float(revenue_total),
                    "by_day": [
                        {"date": str(d["date"]), "amount": float(d["amount"])}
                        for d in revenue_by_day
                    ],
                },
                "top_dishes": top_dishes,
                "peak_hours": peak_hours,
                "orders_by_status": {
                    s: orders.filter(status=s).count()
                    for s in ["pending", "preparing", "ready", "delivered"]
                },
            },
        )


class StaffCreateView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated, IsManager]

    def post(self, request):
        email = request.data.get("email")
        password = request.data.get("password")
        name = request.data.get("name", "")
        role = request.data.get("role")
        username = request.data.get("username") or None

        if not email or not password or not role:
            return Response(
                {"detail": "Email, password, and role required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if role not in ["kitchen_staff", "waiter", "manager"]:
            return Response(
                {"detail": "Role must be kitchen_staff, waiter, or manager"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if User.objects.filter(email=email).exists():
            return Response(
                {"detail": "Email already registered"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if username and User.objects.filter(username=username).exists():
            return Response(
                {"detail": "Username already taken"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = User.objects.create_user(
            email=email, password=password, name=name, role=role, username=username
        )
        return Response(
            {"id": user.id, "email": user.email, "name": user.name, "role": user.role},
            status=status.HTTP_201_CREATED,
        )


class InvoiceListView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated, IsManager]

    def get(self, request):
        invoices = Invoice.objects.select_related(
            "order",
            "order__customer",
            "order__table",
        ).order_by("-created_at")
        return Response(
            [
                {
                    "id": inv.id,
                    "order_id": inv.order_id,
                    "total_amount": str(inv.total_amount),
                    "status": inv.status,
                    "customer_email": inv.order.customer.email,
                    "table_number": inv.order.table.table_number,
                    "created_at": inv.created_at,
                    "paid_at": inv.paid_at,
                }
                for inv in invoices
            ],
        )


class PricingRuleListCreateView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated, IsManager]

    def get(self, request):
        rules = PricingRule.objects.all().order_by("demand_threshold")
        return Response(
            [
                {
                    "id": r.id,
                    "demand_threshold": r.demand_threshold,
                    "multiplier": str(r.multiplier),
                    "time_start": r.time_start,
                    "time_end": r.time_end,
                }
                for r in rules
            ],
        )

    def post(self, request):
        rule = PricingRule.objects.create(
            demand_threshold=request.data.get("demand_threshold", 10),
            multiplier=request.data.get("multiplier", 1.2),
            time_start=request.data.get("time_start"),
            time_end=request.data.get("time_end"),
            created_by=request.user,
        )
        return Response(
            {
                "id": rule.id,
                "demand_threshold": rule.demand_threshold,
                "multiplier": str(rule.multiplier),
            },
            status=status.HTTP_201_CREATED,
        )


class PricingRuleDeleteView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated, IsManager]

    def delete(self, request, pk):
        try:
            rule = PricingRule.objects.get(pk=pk)
        except PricingRule.DoesNotExist:
            return Response({"detail": "Not found"}, status=status.HTTP_404_NOT_FOUND)
        rule.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class SimulationLiveView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated, IsManager]

    def get(self, request):
        ensure_default_pricing_rules(request.user)
        return Response(get_live_data())


class SimulationStartView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated, IsManager]

    def post(self, request):
        task_id = cache.get(SIMULATION_TASK_ID_KEY)
        if _task_is_running(task_id):
            return Response(
                {
                    "detail": "Simulation is already running.",
                    "task_id": task_id,
                    "state": AsyncResult(task_id).state,
                },
                status=status.HTTP_409_CONFLICT,
            )

        try:
            orders = min(max(int(request.data.get("orders", 100)), 1), 500)
            interval = min(max(float(request.data.get("interval", 0.25)), 0.0), 10.0)
        except (TypeError, ValueError):
            return Response(
                {"detail": "orders must be an integer and interval must be a number."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        ensure_default_pricing_rules(request.user)
        task = run_demo_simulation.delay(orders=orders, interval=interval)
        cache.set(SIMULATION_TASK_ID_KEY, task.id, timeout=60 * 60)

        return Response(
            {
                "detail": "Simulation started.",
                "task_id": task.id,
                "state": task.state,
                "orders": orders,
                "interval": interval,
            },
            status=status.HTTP_202_ACCEPTED,
        )


class SimulationStopView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated, IsManager]

    def post(self, request):
        task_id = cache.get(SIMULATION_TASK_ID_KEY)
        if not task_id:
            return Response({"detail": "Simulation is not running.", "running": False})

        AsyncResult(task_id).revoke(terminate=True, signal="SIGTERM")
        cache.delete(SIMULATION_TASK_ID_KEY)

        return Response(
            {"detail": "Simulation stopped.", "running": False, "task_id": task_id},
        )


class SimulationStatusView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated, IsManager]

    def get(self, request):
        task_id = cache.get(SIMULATION_TASK_ID_KEY)
        if not task_id:
            return Response({"running": False, "state": "IDLE", "task_id": None})

        task = AsyncResult(task_id)
        if task.state in {"SUCCESS", "FAILURE", "REVOKED"}:
            cache.delete(SIMULATION_TASK_ID_KEY)

        return Response(
            {
                "running": task.state in {"PENDING", "STARTED", "RETRY"},
                "state": task.state,
                "task_id": task_id,
            },
        )


class SimulationResetView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated, IsManager]

    def post(self, request):
        task_id = cache.get(SIMULATION_TASK_ID_KEY)
        if task_id:
            AsyncResult(task_id).revoke(terminate=True, signal="SIGTERM")
            cache.delete(SIMULATION_TASK_ID_KEY)

        result = reset_demo_data()
        return Response(
            {
                "detail": (
                    "Demo data reset: demo orders cleared and demo tables freed."
                ),
                **result,
            },
            status=status.HTTP_200_OK,
        )


def _task_is_running(task_id):
    if not task_id:
        return False
    return AsyncResult(task_id).state in {"PENDING", "STARTED", "RETRY"}
