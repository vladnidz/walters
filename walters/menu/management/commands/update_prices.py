from django.core.management.base import BaseCommand

from walters.menu.models import MenuItem
from walters.menu.models import PricingRule
from walters.menu.pricing import calculate_dynamic_price


class Command(BaseCommand):
    help = "Updates the prices of menu items based on current demand"

    def handle(self, *args, **options):
        items = MenuItem.objects.filter(available=True)
        rules = PricingRule.objects.all().order_by("demand_threshold")

        updated_count = 0
        for item in items:
            old_price = item.price
            calculate_dynamic_price(item, list(rules))
            if old_price != item.price:
                updated_count += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Updated price for {item.name}: {old_price} -> {item.price}",
                    )
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully evaluated all items. {updated_count} prices updated."
            )
        )
