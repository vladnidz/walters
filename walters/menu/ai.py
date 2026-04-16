from __future__ import annotations

import json
import logging

import httpx
from django.conf import settings
from django.db.models import Count

from walters.menu.models import MenuItem
from walters.orders.models import OrderItem

logger = logging.getLogger(__name__)


def _fallback_recommendations(menu_items, limit: int = 3):
    top_items = (
        MenuItem.objects.filter(id__in=menu_items.values("id"), available=True)
        .annotate(order_count=Count("order_items"))
        .order_by("-order_count", "name")[:limit]
    )
    return [
        {
            "id": item.id,
            "name": item.name,
            "price": item.price,
            "reason": "Popular item",
        }
        for item in top_items
    ]


def get_recommendations(user, menu_items):
    try:
        recent_orders = (
            OrderItem.objects.filter(order__customer=user)
            .select_related("menu_item")
            .order_by("-order__created_at")[:20]
        )
        history = [item.menu_item.name for item in recent_orders]
        if not history:
            return _fallback_recommendations(menu_items)

        available_menu = [{"id": mi.id, "name": mi.name} for mi in menu_items]
        prompt = (
            f"Based on order history: {history}. "
            f"Available menu: {available_menu}. "
            "Recommend 3 dishes. Return JSON: [{id, name, reason}]"
        )

        response = httpx.post(
            f"{settings.OLLAMA_URL}/api/generate",
            json={"model": settings.OLLAMA_MODEL, "prompt": prompt, "stream": False},
            timeout=30.0,
        )
        response.raise_for_status()
        data = response.json()
        recs = json.loads(data.get("response", "[]"))
        result = []
        for rec in recs:
            mi = menu_items.filter(id=rec.get("id")).first()
            if mi:
                result.append(
                    {
                        "id": mi.id,
                        "name": mi.name,
                        "price": mi.price,
                        "reason": rec.get("reason", "AI recommended"),
                    }
                )
        return result[:3] if result else _fallback_recommendations(menu_items)
    except (httpx.HTTPError, json.JSONDecodeError, ValueError):
        logger.exception("ollama recommendations failed, using fallback")
        return _fallback_recommendations(menu_items)
