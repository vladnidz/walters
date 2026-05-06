"""Live simulation analytics helpers."""
from datetime import timedelta

from django.db.models import Count
from django.utils import timezone

from walters.menu.models import MenuItem
from walters.menu.models import PricingRule
from walters.orders.models import Order
from walters.orders.models import OrderItem

WINDOW_MINUTES = 10


def _demand_window(minutes_ago):
    return timezone.now() - timedelta(minutes=minutes_ago)


def get_live_data():
    now = timezone.now()
    window_start = now - timedelta(minutes=WINDOW_MINUTES)
    prev_start = now - timedelta(minutes=WINDOW_MINUTES * 2)

    # Demand counts per item in current and previous windows
    current_demand = {
        row["menu_item_id"]: row["cnt"]
        for row in OrderItem.objects.filter(
            order__created_at__gte=window_start
        ).values("menu_item_id").annotate(cnt=Count("id"))
    }
    previous_demand = {
        row["menu_item_id"]: row["cnt"]
        for row in OrderItem.objects.filter(
            order__created_at__gte=prev_start,
            order__created_at__lt=window_start,
        ).values("menu_item_id").annotate(cnt=Count("id"))
    }

    all_ids = set(current_demand) | set(previous_demand)
    items_by_id = {
        item.id: item
        for item in MenuItem.objects.filter(id__in=all_ids)
    } if all_ids else {}

    # Build top dishes sorted by current demand
    top_dishes = []
    for item_id in sorted(all_ids, key=lambda x: current_demand.get(x, 0), reverse=True)[:10]:
        item = items_by_id.get(item_id)
        if not item:
            continue
        cur = current_demand.get(item_id, 0)
        prev = previous_demand.get(item_id, 0)
        if prev > 0:
            trend = round((cur - prev) / prev * 100, 1)
        else:
            trend = 100.0 if cur > 0 else 0.0
        top_dishes.append({
            "id": item.id,
            "name": item.name,
            "category": item.category,
            "current_price": str(item.price),
            "orders_last_window": cur,
            "orders_previous_window": prev,
            "trend_percent": trend,
        })

    # Recommendation candidates — items with rising demand
    recommendations = [
        {
            "id": d["id"],
            "name": d["name"],
            "score": round(min(d["orders_last_window"] / max(d["orders_previous_window"], 1), 5.0), 2),
            "trend_percent": d["trend_percent"],
            "orders_last_window": d["orders_last_window"],
            "orders_previous_window": d["orders_previous_window"],
            "reason": _make_reason(d),
        }
        for d in top_dishes
        if d["trend_percent"] > 0
    ][:5]

    # Price changes — items where a pricing rule applied
    price_changes = _get_price_changes(items_by_id, current_demand)

    # Active order counts
    orders_qs = Order.objects.all()
    active_counts = {
        s: orders_qs.filter(status=s).count()
        for s in ["pending", "preparing", "ready"]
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


def _make_reason(dish):
    trend = dish["trend_percent"]
    cur = dish["orders_last_window"]
    prev = dish["orders_previous_window"]
    if prev == 0:
        return f"New demand: {cur} orders in the last {WINDOW_MINUTES} minutes"
    return (
        f"Demand {'increased' if trend > 0 else 'decreased'} by {abs(trend):.0f}% "
        f"in the last {WINDOW_MINUTES} minutes "
        f"({prev} → {cur} orders)"
    )


def _get_price_changes(items_by_id, current_demand):
    rules = list(PricingRule.objects.all().order_by("demand_threshold"))
    if not rules:
        return []

    changes = []
    for item_id, item in items_by_id.items():
        demand = current_demand.get(item_id, 0)
        for rule in rules:
            if demand > rule.demand_threshold:
                new_price = float(item.price) * float(rule.multiplier)
                old_price = float(item.price)
                change_pct = round((new_price - old_price) / old_price * 100, 1)
                if change_pct != 0:
                    changes.append({
                        "id": item.id,
                        "name": item.name,
                        "old_price": f"{old_price:.2f}",
                        "current_price": f"{new_price:.2f}",
                        "change_percent": change_pct,
                        "orders_window": demand,
                        "applied_rule": {
                            "id": rule.id,
                            "demand_threshold": rule.demand_threshold,
                            "multiplier": str(rule.multiplier),
                        },
                        "reason": (
                            f"High demand: {demand} orders in the last hour "
                            f"(threshold: {rule.demand_threshold})"
                        ),
                    })
                break  # first matching rule wins

    return changes[:10]
