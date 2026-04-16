from decimal import Decimal

from django.utils import timezone

from walters.menu.models import PricingHistory


def calculate_dynamic_price(menu_item, rules):
    from datetime import timedelta

    from walters.orders.models import OrderItem

    now = timezone.now()
    one_hour_ago = now - timedelta(hours=1)
    order_count = OrderItem.objects.filter(
        menu_item=menu_item,
        order__created_at__gte=one_hour_ago,
    ).count()
    current_time = now.time()

    for rule in rules:
        if order_count <= rule.demand_threshold:
            continue
        if rule.time_start and rule.time_end:
            if not (rule.time_start <= current_time <= rule.time_end):
                continue
        new_price = (menu_item.price * rule.multiplier).quantize(Decimal("0.01"))
        if new_price != menu_item.price:
            PricingHistory.objects.create(item=menu_item, price=new_price, rule=rule)
            menu_item.price = new_price
            menu_item.save(update_fields=["price", "updated_at"])
        return new_price

    return menu_item.price
