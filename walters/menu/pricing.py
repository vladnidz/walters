from datetime import timedelta

from django.utils import timezone

from walters.menu.models import PricingHistory
from walters.orders.models import OrderItem


def calculate_dynamic_price(menu_item, rules):
    """
    Applies the first matching rule.
    (Called by the management command or periodically task).
    """
    now = timezone.now()
    one_hour_ago = now - timedelta(hours=1)

    order_count = OrderItem.objects.filter(
        menu_item=menu_item,
        order__created_at__gte=one_hour_ago,
    ).count()

    current_time = now.time()

    for rule in rules:
        if order_count > rule.demand_threshold:
            time_match = True
            if rule.time_start and rule.time_end:
                if not (rule.time_start <= current_time <= rule.time_end):
                    time_match = False

            if time_match:
                new_price = menu_item.price * rule.multiplier
                if new_price != menu_item.price:
                    # Log history and update price
                    PricingHistory.objects.create(
                        item=menu_item,
                        price=new_price,
                        rule=rule,
                    )
                    menu_item.price = new_price
                    menu_item.save()
                return new_price

    return menu_item.price
