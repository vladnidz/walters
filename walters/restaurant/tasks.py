from __future__ import annotations

import logging
from decimal import Decimal

from celery import shared_task
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def generate_ai_recommendations(self, user_id: int, menu_context: str) -> str:
    """
    Call Anthropic Claude API to generate personalized menu recommendations.
    Returns a recommendation string stored in cache.
    """
    try:
        import anthropic

        client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        message = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=400,
            messages=[
                {
                    "role": "user",
                    "content": (
                        "You are a helpful restaurant assistant. Based on the following "
                        "menu, provide 3 personalized dish recommendations in a friendly, "
                        "concise manner (max 150 words total). Format as a short paragraph.\n\n"
                        f"Available menu:\n{menu_context}"
                    ),
                }
            ],
        )
        recommendation = message.content[0].text
    except Exception as exc:
        logger.exception("AI recommendation failed for user %s", user_id)
        raise self.retry(exc=exc, countdown=10) from exc
    else:
        # Cache the result
        from django.core.cache import cache

        cache.set(f"ai_rec_{user_id}", recommendation, timeout=300)
        return recommendation


@shared_task
def apply_dynamic_pricing() -> dict:
    """
    Periodic task: recalculate menu item prices based on active PricingRule.
    Should be scheduled every hour via Celery Beat.
    """
    from .models import MenuItem
    from .models import PricingHistory
    from .models import PricingRule

    rule = PricingRule.objects.filter(is_active=True).first()
    if not rule:
        return {"updated": 0, "message": "No active pricing rule found"}

    updated = 0
    items = MenuItem.objects.filter(is_available=True)
    for item in items:
        old_price = item.current_price
        count = item.order_count_today

        if count >= rule.high_demand_threshold:
            multiplier = Decimal("1") + rule.high_demand_increase_pct / Decimal("100")
            new_price = (item.base_price * multiplier).quantize(Decimal("0.01"))
            reason = f"High demand ({count} orders today)"
        elif count <= rule.low_demand_threshold:
            multiplier = Decimal("1") - rule.low_demand_decrease_pct / Decimal("100")
            new_price = (item.base_price * multiplier).quantize(Decimal("0.01"))
            reason = f"Low demand ({count} orders today)"
        else:
            new_price = item.base_price
            reason = "Normal demand"

        if new_price != old_price:
            PricingHistory.objects.create(
                menu_item=item,
                old_price=old_price,
                new_price=new_price,
                reason=reason,
            )
            item.current_price = new_price
            item.save(update_fields=["current_price"])
            updated += 1

    return {"updated": updated, "timestamp": timezone.now().isoformat()}


@shared_task
def reset_daily_order_counts() -> None:
    """Reset order_count_today for all menu items. Run at midnight."""
    from .models import MenuItem

    MenuItem.objects.all().update(order_count_today=0)
