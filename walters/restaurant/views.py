from __future__ import annotations

from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.db.models import Avg
from django.db.models import Count
from django.db.models import Sum
from django.http import HttpRequest
from django.http import HttpResponse
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.shortcuts import redirect
from django.shortcuts import render
from django.utils import timezone

from walters.users.forms import StaffCreationForm
from walters.users.models import User

from .models import Category
from .models import Invoice
from .models import MenuItem
from .models import Order
from .models import OrderItem
from .models import Table
from .models import Table


# ---------------------------------------------------------------------------
# Helpers / Mixins
# ---------------------------------------------------------------------------


def role_required(*roles):
    """Decorator that restricts access to users with a specific role."""

    def decorator(view_func):
        @login_required
        def wrapper(request, *args, **kwargs):
            if request.user.role not in roles:
                messages.error(request, "You do not have permission to access that page.")
                return redirect("restaurant:dashboard")
            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


def dashboard_redirect(request: HttpRequest) -> HttpResponse:
    """Redirect authenticated users to their role-specific dashboard."""
    if not request.user.is_authenticated:
        return redirect("account_login")
    role_map = {
        User.Role.CUSTOMER: "restaurant:customer_menu",
        User.Role.KITCHEN: "restaurant:kitchen_display",
        User.Role.WAITER: "restaurant:waiter_dashboard",
        User.Role.MANAGER: "restaurant:manager_dashboard",
    }
    url = role_map.get(request.user.role, "restaurant:customer_menu")
    return redirect(url)


# ---------------------------------------------------------------------------
# Customer Views
# ---------------------------------------------------------------------------


@login_required
@role_required(User.Role.CUSTOMER)
def customer_menu(request: HttpRequest) -> HttpResponse:
    categories = Category.objects.prefetch_related("items").all()
    available_items = MenuItem.objects.filter(is_available=True).select_related("category")
    # Try to get AI recommendations from cache
    ai_rec = cache.get(f"ai_rec_{request.user.pk}", "")
    # Trigger background generation if not cached
    if not ai_rec:
        from .tasks import generate_ai_recommendations

        menu_text = "\n".join(
            f"- {item.name} ({item.category}): {item.description[:80]}"
            for item in available_items[:20]
        )
        generate_ai_recommendations.delay(request.user.pk, menu_text)

    # Find customer's active table assignment
    active_order = (
        Order.objects.filter(
            customer=request.user,
            status__in=[Order.Status.PENDING, Order.Status.PREPARING, Order.Status.READY],
        )
        .select_related("table")
        .first()
    )

    return render(
        request,
        "restaurant/customer/menu.html",
        {
            "categories": categories,
            "menu_items": available_items,
            "ai_recommendation": ai_rec,
            "active_order": active_order,
        },
    )


@login_required
@role_required(User.Role.CUSTOMER)
def place_order(request: HttpRequest) -> HttpResponse:
    if request.method != "POST":
        return redirect("restaurant:customer_menu")

    table_id = request.POST.get("table_id")
    special_requests = request.POST.get("special_requests", "")
    item_ids = request.POST.getlist("item_ids")
    quantities = request.POST.getlist("quantities")

    if not table_id or not item_ids:
        messages.error(request, "Please select a table and at least one item.")
        return redirect("restaurant:customer_menu")

    table = get_object_or_404(Table, pk=table_id)

    order = Order.objects.create(
        customer=request.user,
        table=table,
        special_requests=special_requests,
        status=Order.Status.PENDING,
    )

    for item_id, qty_str in zip(item_ids, quantities, strict=False):
        try:
            qty = max(1, int(qty_str))
        except (ValueError, TypeError):
            qty = 1
        menu_item = get_object_or_404(MenuItem, pk=item_id, is_available=True)
        OrderItem.objects.create(
            order=order,
            menu_item=menu_item,
            quantity=qty,
            unit_price=menu_item.current_price,
        )
        # Update popularity counters
        MenuItem.objects.filter(pk=menu_item.pk).update(
            order_count_today=menu_item.order_count_today + qty,
            order_count_total=menu_item.order_count_total + qty,
        )

    order.calculate_total()
    table.status = Table.Status.OCCUPIED
    table.save(update_fields=["status"])

    messages.success(request, f"Order #{order.pk} placed successfully!")
    return redirect("restaurant:order_status", pk=order.pk)


@login_required
@role_required(User.Role.CUSTOMER)
def order_status(request: HttpRequest, pk: int) -> HttpResponse:
    order = get_object_or_404(Order, pk=pk, customer=request.user)
    return render(request, "restaurant/customer/order_status.html", {"order": order})


@login_required
@role_required(User.Role.CUSTOMER)
def customer_bill(request: HttpRequest, table_id: int) -> HttpResponse:
    table = get_object_or_404(Table, pk=table_id)
    invoice = Invoice.objects.filter(table=table, status=Invoice.Status.UNPAID).first()
    if not invoice:
        messages.info(request, "No unpaid bill found for this table.")
        return redirect("restaurant:customer_menu")
    return render(request, "restaurant/customer/bill.html", {"invoice": invoice, "table": table})


@login_required
@role_required(User.Role.CUSTOMER)
def pay_bill(request: HttpRequest, invoice_id: int) -> HttpResponse:
    invoice = get_object_or_404(Invoice, pk=invoice_id, status=Invoice.Status.UNPAID)
    invoice.status = Invoice.Status.PAID
    invoice.paid_at = timezone.now()
    invoice.save(update_fields=["status", "paid_at"])

    # Free the table if no more unpaid invoices
    table = invoice.table
    if not Invoice.objects.filter(table=table, status=Invoice.Status.UNPAID).exists():
        table.status = Table.Status.FREE
        table.save(update_fields=["status"])

    messages.success(request, "Payment successful! Thank you.")
    return redirect("restaurant:customer_menu")


@login_required
def tables_api(request: HttpRequest) -> JsonResponse:
    """Return free tables as JSON for the order form selector."""
    tables = list(
        Table.objects.filter(status=Table.Status.FREE).values("id", "number", "capacity")
    )
    return JsonResponse(tables, safe=False)


@login_required
@role_required(User.Role.CUSTOMER)
def ai_recommendations_ajax(request: HttpRequest) -> JsonResponse:
    """Return cached AI recommendations as JSON (polled by JS)."""
    rec = cache.get(f"ai_rec_{request.user.pk}", "")
    if not rec:
        # Trigger generation
        available_items = MenuItem.objects.filter(is_available=True).select_related("category")
        menu_text = "\n".join(
            f"- {item.name} ({item.category}): {item.description[:80]}"
            for item in available_items[:20]
        )
        from .tasks import generate_ai_recommendations

        generate_ai_recommendations.delay(request.user.pk, menu_text)
    return JsonResponse({"recommendation": rec})


# ---------------------------------------------------------------------------
# Kitchen Staff Views
# ---------------------------------------------------------------------------


@login_required
@role_required(User.Role.KITCHEN)
def kitchen_display(request: HttpRequest) -> HttpResponse:
    active_orders = (
        Order.objects.filter(status__in=[Order.Status.PENDING, Order.Status.PREPARING])
        .select_related("table", "customer")
        .prefetch_related("items__menu_item")
        .order_by("created_at")
    )
    return render(
        request, "restaurant/kitchen/display.html", {"orders": active_orders}
    )


@login_required
@role_required(User.Role.KITCHEN)
def kitchen_update_status(request: HttpRequest, pk: int) -> HttpResponse:
    if request.method != "POST":
        return redirect("restaurant:kitchen_display")

    order = get_object_or_404(
        Order, pk=pk, status__in=[Order.Status.PENDING, Order.Status.PREPARING]
    )
    new_status = request.POST.get("status")
    allowed_transitions = {
        Order.Status.PENDING: Order.Status.PREPARING,
        Order.Status.PREPARING: Order.Status.READY,
    }
    if new_status != allowed_transitions.get(order.status):
        messages.error(request, "Invalid status transition.")
        return redirect("restaurant:kitchen_display")

    order.status = new_status
    order.save(update_fields=["status"])
    messages.success(request, f"Order #{pk} updated to {order.get_status_display()}.")
    return redirect("restaurant:kitchen_display")


# ---------------------------------------------------------------------------
# Waiter Views
# ---------------------------------------------------------------------------


@login_required
@role_required(User.Role.WAITER)
def waiter_dashboard(request: HttpRequest) -> HttpResponse:
    ready_orders = (
        Order.objects.filter(status=Order.Status.READY)
        .select_related("table", "customer")
        .prefetch_related("items__menu_item")
    )
    tables = Table.objects.all().select_related("assigned_waiter")
    return render(
        request,
        "restaurant/waiter/dashboard.html",
        {"ready_orders": ready_orders, "tables": tables},
    )


@login_required
@role_required(User.Role.WAITER)
def waiter_deliver_order(request: HttpRequest, pk: int) -> HttpResponse:
    if request.method != "POST":
        return redirect("restaurant:waiter_dashboard")

    order = get_object_or_404(Order, pk=pk, status=Order.Status.READY)
    order.status = Order.Status.DELIVERED
    order.save(update_fields=["status"])

    # Auto-generate invoice for table if all orders delivered/completed
    table = order.table
    pending_orders = Order.objects.filter(
        table=table, status__in=[Order.Status.PENDING, Order.Status.PREPARING, Order.Status.READY]
    ).exclude(pk=pk)
    if not pending_orders.exists():
        _generate_invoice_for_table(table)

    messages.success(request, f"Order #{pk} marked as delivered.")
    return redirect("restaurant:waiter_dashboard")


@login_required
@role_required(User.Role.WAITER)
def waiter_assign_table(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        table_id = request.POST.get("table_id")
        table = get_object_or_404(Table, pk=table_id, status=Table.Status.FREE)
        table.status = Table.Status.OCCUPIED
        table.assigned_waiter = request.user
        table.save(update_fields=["status", "assigned_waiter"])
        messages.success(request, f"Table {table.number} assigned.")
        return redirect("restaurant:waiter_dashboard")

    free_tables = Table.objects.filter(status=Table.Status.FREE)
    return render(
        request, "restaurant/waiter/assign_table.html", {"free_tables": free_tables}
    )


def _generate_invoice_for_table(table: Table) -> Invoice | None:
    """Create an invoice for all completed/delivered orders on a table."""
    orders = Order.objects.filter(
        table=table,
        status__in=[Order.Status.DELIVERED, Order.Status.COMPLETED],
    ).exclude(invoices__isnull=False)

    if not orders.exists():
        return None

    total = orders.aggregate(t=Sum("total_price"))["t"] or Decimal("0.00")
    invoice = Invoice.objects.create(table=table, total_amount=total)
    invoice.orders.set(orders)
    return invoice


# ---------------------------------------------------------------------------
# Manager Views
# ---------------------------------------------------------------------------


@login_required
@role_required(User.Role.MANAGER)
def manager_dashboard(request: HttpRequest) -> HttpResponse:
    today = timezone.now().date()
    # Revenue stats
    today_revenue = (
        Invoice.objects.filter(status=Invoice.Status.PAID, paid_at__date=today).aggregate(
            t=Sum("total_amount")
        )["t"]
        or Decimal("0.00")
    )
    total_revenue = (
        Invoice.objects.filter(status=Invoice.Status.PAID).aggregate(t=Sum("total_amount"))["t"]
        or Decimal("0.00")
    )
    # Popular dishes (top 5)
    popular_items = (
        MenuItem.objects.order_by("-order_count_total")
        .values("name", "order_count_total", "current_price")[:5]
    )
    # Order stats
    orders_today = Order.objects.filter(created_at__date=today).count()
    avg_order_value = (
        Order.objects.filter(created_at__date=today).aggregate(a=Avg("total_price"))["a"]
        or Decimal("0.00")
    )
    # Orders by status
    status_counts = (
        Order.objects.filter(created_at__date=today)
        .values("status")
        .annotate(count=Count("id"))
    )
    return render(
        request,
        "restaurant/manager/dashboard.html",
        {
            "today_revenue": today_revenue,
            "total_revenue": total_revenue,
            "popular_items": popular_items,
            "orders_today": orders_today,
            "avg_order_value": avg_order_value,
            "status_counts": status_counts,
        },
    )


@login_required
@role_required(User.Role.MANAGER)
def manager_menu_list(request: HttpRequest) -> HttpResponse:
    items = MenuItem.objects.select_related("category").order_by("category__name", "name")
    return render(request, "restaurant/manager/menu_list.html", {"items": items})


@login_required
@role_required(User.Role.MANAGER)
def manager_menu_create(request: HttpRequest) -> HttpResponse:
    from .forms import MenuItemForm

    if request.method == "POST":
        form = MenuItemForm(request.POST, request.FILES)
        if form.is_valid():
            item = form.save(commit=False)
            item.current_price = item.base_price
            item.save()
            messages.success(request, f"'{item.name}' added to menu.")
            return redirect("restaurant:manager_menu_list")
    else:
        form = MenuItemForm()
    return render(request, "restaurant/manager/menu_form.html", {"form": form, "action": "Add"})


@login_required
@role_required(User.Role.MANAGER)
def manager_menu_edit(request: HttpRequest, pk: int) -> HttpResponse:
    from .forms import MenuItemForm

    item = get_object_or_404(MenuItem, pk=pk)
    if request.method == "POST":
        form = MenuItemForm(request.POST, request.FILES, instance=item)
        if form.is_valid():
            form.save()
            messages.success(request, f"'{item.name}' updated.")
            return redirect("restaurant:manager_menu_list")
    else:
        form = MenuItemForm(instance=item)
    return render(
        request, "restaurant/manager/menu_form.html", {"form": form, "action": "Edit", "item": item}
    )


@login_required
@role_required(User.Role.MANAGER)
def manager_menu_delete(request: HttpRequest, pk: int) -> HttpResponse:
    item = get_object_or_404(MenuItem, pk=pk)
    if request.method == "POST":
        name = item.name
        item.delete()
        messages.success(request, f"'{name}' removed from menu.")
        return redirect("restaurant:manager_menu_list")
    return render(request, "restaurant/manager/menu_confirm_delete.html", {"item": item})


@login_required
@role_required(User.Role.MANAGER)
def manager_staff_list(request: HttpRequest) -> HttpResponse:
    staff = User.objects.filter(
        role__in=[User.Role.KITCHEN, User.Role.WAITER, User.Role.MANAGER]
    ).order_by("role", "email")
    return render(request, "restaurant/manager/staff_list.html", {"staff": staff})


@login_required
@role_required(User.Role.MANAGER)
def manager_staff_create(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        form = StaffCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Staff account created.")
            return redirect("restaurant:manager_staff_list")
    else:
        form = StaffCreationForm()
    return render(request, "restaurant/manager/staff_form.html", {"form": form})


@login_required
@role_required(User.Role.MANAGER)
def manager_orders(request: HttpRequest) -> HttpResponse:
    orders = (
        Order.objects.select_related("table", "customer")
        .prefetch_related("items__menu_item")
        .order_by("-created_at")
    )
    status_filter = request.GET.get("status", "")
    if status_filter:
        orders = orders.filter(status=status_filter)
    return render(
        request,
        "restaurant/manager/orders.html",
        {"orders": orders, "status_filter": status_filter, "statuses": Order.Status},
    )


@login_required
@role_required(User.Role.MANAGER)
def manager_pricing(request: HttpRequest) -> HttpResponse:
    from .forms import PricingRuleForm

    rules = PricingRule.objects.order_by("-created_at")
    if request.method == "POST":
        form = PricingRuleForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Pricing rule saved.")
            return redirect("restaurant:manager_pricing")
    else:
        form = PricingRuleForm()
    return render(
        request,
        "restaurant/manager/pricing.html",
        {"rules": rules, "form": form},
    )


@login_required
@role_required(User.Role.MANAGER)
def manager_pricing_delete(request: HttpRequest, pk: int) -> HttpResponse:
    rule = get_object_or_404(PricingRule, pk=pk)
    if request.method == "POST":
        rule.delete()
        messages.success(request, "Pricing rule deleted.")
    return redirect("restaurant:manager_pricing")


@login_required
@role_required(User.Role.MANAGER)
def manager_run_pricing(request: HttpRequest) -> HttpResponse:
    """Manually trigger dynamic pricing recalculation."""
    if request.method == "POST":
        from .tasks import apply_dynamic_pricing

        result = apply_dynamic_pricing.delay()
        messages.success(request, f"Dynamic pricing task queued (task id: {result.id}).")
    return redirect("restaurant:manager_pricing")


@login_required
@role_required(User.Role.MANAGER)
def manager_generate_invoice(request: HttpRequest, table_id: int) -> HttpResponse:
    """Manually generate an invoice for a table."""
    if request.method == "POST":
        table = get_object_or_404(Table, pk=table_id)
        invoice = _generate_invoice_for_table(table)
        if invoice:
            messages.success(request, f"Invoice #{invoice.pk} generated.")
        else:
            messages.info(request, "No eligible orders found for invoicing.")
    return redirect("restaurant:manager_orders")
