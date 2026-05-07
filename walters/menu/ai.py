import json
from http import HTTPStatus

import httpx
from django.db.models import Count

from walters.orders.models import OrderItem


def get_recommendations(user, menu_items):
    # Fallback function
    def get_fallback():
        top_items = (
            OrderItem.objects.values("menu_item_id")
            .annotate(total_orders=Count("id"))
            .order_by("-total_orders")[:3]
        )
        top_ids = [item["menu_item_id"] for item in top_items]
        # if no orders at all or fewer than 3, just pick first available
        if not top_ids:
            return list(menu_items[:3])
        return list(menu_items.filter(id__in=top_ids))

    try:
        # Get user's last 20 orders items
        recent_orders = (
            OrderItem.objects.filter(order__customer=user)
            .select_related("menu_item")
            .order_by("-order__created_at")[:20]
        )
        history = [item.menu_item.name for item in recent_orders]

        if not history:
            return get_fallback()

        available_menu = [{"id": mi.id, "name": mi.name} for mi in menu_items]

        prompt = f"""
        Based on order history: {history}.
        Available menu: {available_menu}.
        Recommend 3 dishes. Return JSON exactly in this format, and no other text:
        [
            {{"id": 1, "name": "Dish Name", "reason": "Because..."}}
        ]
        """

        response = httpx.post(
            "http://ollama:11434/api/generate",
            json={"model": "llama3.2", "prompt": prompt, "stream": False},
            timeout=30.0,
        )

        if response.status_code == HTTPStatus.OK:
            data = response.json()
            try:
                # ollama response is in data['response']
                recs = json.loads(data["response"])
                result = []
                for rec in recs:
                    mi = menu_items.filter(id=rec["id"]).first()
                    if mi:
                        result.append(
                            {
                                "id": mi.id,
                                "name": mi.name,
                                "price": mi.price,
                                "reason": rec.get("reason", "AI Recommended"),
                            }
                        )
                return result if len(result) > 0 else get_fallback()
            except json.JSONDecodeError:
                return get_fallback()
        else:
            return get_fallback()
    except (httpx.HTTPError, KeyError, TypeError, ValueError):
        return get_fallback()
