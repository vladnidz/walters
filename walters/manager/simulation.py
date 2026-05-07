"""Live simulation analytics and demo-order helpers."""

import random
import time
from datetime import timedelta
from decimal import Decimal

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.contrib.auth import get_user_model
from django.db.models import Sum
from django.utils import timezone

from walters.billing.models import Invoice
from walters.menu.models import MenuItem
from walters.menu.models import PricingRule
from walters.orders.models import Order
from walters.orders.models import OrderItem
from walters.orders.models import Table

WINDOW_MINUTES = 10
SIMULATION_GROUP = "simulation"
SIMULATION_TASK_ID_KEY = "manager.simulation.task_id"
DEMO_CUSTOMER_EMAILS = tuple(f"customer{i}@test.com" for i in range(1, 6))
DEFAULT_PRICING_RULES = (
    (2, Decimal("1.10")),
    (4, Decimal("1.20")),
    (7, Decimal("1.35")),
)
BROADCAST_INTERVAL_SECONDS = 0.5

User = get_user_model()


def ensure_default_pricing_rules(created_by=None):
    """Ensure the demo has visible dynamic-pricing thresholds."""
    created = 0
    for threshold, multiplier in DEFAULT_PRICING_RULES:
        _, was_created = PricingRule.objects.get_or_create(
            demand_threshold=threshold,
            defaults={"multiplier": multiplier, "created_by": created_by},
        )
        created += int(was_created)
    return created


def get_live_data():
    now = timezone.now()
    window_start = now - timedelta(minutes=WINDOW_MINUTES)
    prev_start = now - timedelta(minutes=WINDOW_MINUTES * 2)

    current_demand = _demand_by_item(
        OrderItem.objects.filter(order__created_at__gte=window_start),
    )
    previous_demand = _demand_by_item(
        OrderItem.objects.filter(
            order__created_at__gte=prev_start,
            order__created_at__lt=window_start,
        ),
    )

    all_ids = set(current_demand) | set(previous_demand)
    items_by_id = (
        {item.id: item for item in MenuItem.objects.filter(id__in=all_ids)}
        if all_ids
        else {}
    )

    top_dishes = _build_top_dishes(
        all_ids,
        items_by_id,
        current_demand,
        previous_demand,
    )
    recommendations = [
        {
            "id": dish["id"],
            "name": dish["name"],
            "score": round(
                min(
                    dish["orders_last_window"] / max(dish["orders_previous_window"], 1),
                    5.0,
                ),
                2,
            ),
            "trend_percent": dish["trend_percent"],
            "orders_last_window": dish["orders_last_window"],
            "orders_previous_window": dish["orders_previous_window"],
            "reason": _make_reason(dish),
        }
        for dish in top_dishes
        if dish["trend_percent"] > 0
    ][:5]

    price_changes = _get_price_changes(items_by_id, current_demand)
    orders_qs = Order.objects.all()
    active_counts = {
        status_name: orders_qs.filter(status=status_name).count()
        for status_name in ["pending", "preparing", "ready"]
    }

    return {
        "window_minutes": WINDOW_MINUTES,
        "top_dishes": top_dishes,
        "recommendations": recommendations,
        "price_changes": price_changes,
        "active_orders": sum(active_counts.values()),
        "pending_count": active_counts["pending"],
        "preparing_count": active_counts["preparing"],
        "ready_count": active_counts["ready"],
    }


def create_simulated_orders(order_count=20, interval=0.0, *, infinite=False):
    ensure_default_pricing_rules()
    customers = list(User.objects.filter(email__in=DEMO_CUSTOMER_EMAILS))
    if not customers:
        customers = list(User.objects.filter(role="customer"))
    menu_items = list(MenuItem.objects.filter(available=True))

    if not customers:
        message = "No customer accounts found. Run seed_demo_restaurant first."
        raise RuntimeError(message)
    if not menu_items:
        message = "No menu items found. Run seed_demo_menu first."
        raise RuntimeError(message)

    created = 0
    last_broadcast_at = 0.0
    while infinite or created < order_count:
        customer = random.choice(customers)  # noqa: S311
        table = _get_or_prepare_table(customer)
        if table is None:
            _sleep_if_needed(interval)
            continue

        if Order.objects.filter(
            customer=customer,
            status__in=["pending", "preparing", "ready"],
        ).exists():
            _sleep_if_needed(interval)
            continue

        order = _create_order(customer, table, menu_items)
        _advance_order(order)
        created += 1

        now = time.monotonic()
        if now - last_broadcast_at >= BROADCAST_INTERVAL_SECONDS:
            broadcast_simulation_update()
            last_broadcast_at = now

        if interval > 0:
            time.sleep(interval)

    broadcast_simulation_update()
    return created


def reset_demo_data():
    demo_orders = Order.objects.filter(customer__email__in=DEMO_CUSTOMER_EMAILS)
    invoice_count = Invoice.objects.filter(order__in=demo_orders).count()
    order_count = demo_orders.count()

    Invoice.objects.filter(order__in=demo_orders).delete()
    demo_orders.delete()

    freed_tables = Table.objects.filter(
        assigned_customer__email__in=DEMO_CUSTOMER_EMAILS
    ).update(
        status="free",
        assigned_customer=None,
    )

    broadcast_simulation_update()
    return {
        "orders_deleted": order_count,
        "invoices_deleted": invoice_count,
        "tables_freed": freed_tables,
    }


def broadcast_simulation_update():
    channel_layer = get_channel_layer()
    if channel_layer is None:
        return
    async_to_sync(channel_layer.group_send)(
        SIMULATION_GROUP,
        {"type": "simulation_update", "data": get_live_data()},
    )


def _sleep_if_needed(interval):
    if interval > 0:
        time.sleep(interval)


def _demand_by_item(queryset):
    return {
        row["menu_item_id"]: row["quantity"] or 0
        for row in queryset.values("menu_item_id").annotate(quantity=Sum("quantity"))
    }


def _build_top_dishes(all_ids, items_by_id, current_demand, previous_demand):
    top_dishes = []
    sorted_ids = sorted(
        all_ids,
        key=lambda item_id: current_demand.get(item_id, 0),
        reverse=True,
    )
    for item_id in sorted_ids[:10]:
        item = items_by_id.get(item_id)
        if item is None:
            continue
        cur = current_demand.get(item_id, 0)
        prev = previous_demand.get(item_id, 0)
        trend = (
            round((cur - prev) / prev * 100, 1)
            if prev > 0
            else 100.0
            if cur > 0
            else 0.0
        )
        top_dishes.append(
            {
                "id": item.id,
                "name": item.name,
                "category": item.category,
                "current_price": str(item.price),
                "orders_last_window": cur,
                "orders_previous_window": prev,
                "trend_percent": trend,
            },
        )
    return top_dishes


def _make_reason(dish):
    trend = dish["trend_percent"]
    cur = dish["orders_last_window"]
    prev = dish["orders_previous_window"]
    if prev == 0:
        return f"New demand: {cur} ordered in the last {WINDOW_MINUTES} minutes"
    return (
        f"Demand {'increased' if trend > 0 else 'decreased'} by {abs(trend):.0f}% "
        f"in the last {WINDOW_MINUTES} minutes "
        f"({prev} -> {cur} ordered)"
    )


def _get_price_changes(items_by_id, current_demand):
    rules = list(PricingRule.objects.all().order_by("-demand_threshold"))
    if not rules:
        return []

    changes = []
    for item_id, item in items_by_id.items():
        demand = current_demand.get(item_id, 0)
        for rule in rules:
            if demand <= rule.demand_threshold:
                continue

            old_price = Decimal(item.price)
            new_price = old_price * Decimal(rule.multiplier)
            change_pct = round((new_price - old_price) / old_price * Decimal("100"), 1)
            if change_pct != 0:
                changes.append(
                    {
                        "id": item.id,
                        "name": item.name,
                        "old_price": f"{old_price:.2f}",
                        "current_price": f"{new_price:.2f}",
                        "change_percent": float(change_pct),
                        "orders_window": demand,
                        "applied_rule": {
                            "id": rule.id,
                            "demand_threshold": rule.demand_threshold,
                            "multiplier": str(rule.multiplier),
                        },
                        "reason": (
                            f"Demand hit {demand} ordered in the last "
                            f"{WINDOW_MINUTES} minutes "
                            f"(rule: >{rule.demand_threshold})"
                        ),
                    },
                )
            break

    return sorted(changes, key=lambda item: item["orders_window"], reverse=True)[:10]


def _get_or_prepare_table(customer):
    existing = Table.objects.filter(
        assigned_customer=customer, status="occupied"
    ).first()
    if existing:
        return existing
    free = Table.objects.filter(status="free").order_by("?").first()
    if free is None:
        return None
    free.assigned_customer = customer
    free.status = "occupied"
    free.save(update_fields=["assigned_customer", "status", "updated_at"])
    return free


def _create_order(customer, table, menu_items):
    order = Order.objects.create(table=table, customer=customer, status="pending")
    sample_size = min(random.randint(1, 4), len(menu_items))  # noqa: S311
    sample = random.sample(menu_items, sample_size)
    for item in sample:
        OrderItem.objects.create(
            order=order,
            menu_item=item,
            quantity=random.randint(1, 3),  # noqa: S311
            price_at_order=item.price,
        )
    return order


def _advance_order(order):
    for status_name in ["preparing", "ready", "delivered"]:
        order.status = status_name
        order.save(update_fields=["status", "updated_at"])

    total = sum(item.quantity * item.price_at_order for item in order.items.all())
    invoice, _ = Invoice.objects.get_or_create(
        order=order, defaults={"total_amount": total}
    )
    invoice.status = "paid"
    invoice.total_amount = total
    invoice.paid_at = timezone.now()
    invoice.save(update_fields=["status", "total_amount", "paid_at"])

    order.table.status = "free"
    order.table.assigned_customer = None
    order.table.save(update_fields=["status", "assigned_customer", "updated_at"])
