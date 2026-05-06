import random
import time

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from walters.billing.models import Invoice
from walters.menu.models import MenuItem
from walters.orders.models import Order
from walters.orders.models import OrderItem
from walters.orders.models import Table

User = get_user_model()


def _get_or_prepare_table(customer):
    """Assign a free table to the customer, or find their existing one."""
    existing = Table.objects.filter(assigned_customer=customer, status="occupied").first()
    if existing:
        return existing
    free = Table.objects.filter(status="free").order_by("?").first()
    if not free:
        return None
    free.assigned_customer = customer
    free.status = "occupied"
    free.save()
    return free


def _create_order(customer, table, menu_items):
    """Create a complete order with 1-4 random items."""
    order = Order.objects.create(table=table, customer=customer, status="pending")
    sample = random.sample(list(menu_items), min(random.randint(1, 4), len(menu_items)))
    for item in sample:
        qty = random.randint(1, 3)
        OrderItem.objects.create(order=order, menu_item=item, quantity=qty, price_at_order=item.price)
    return order


def _advance_order(order):
    """Advance order through the full status workflow and pay the invoice."""
    transitions = ["preparing", "ready", "delivered"]
    for status in transitions:
        order.status = status
        order.save()

    total = sum(i.quantity * i.price_at_order for i in order.items.all())
    invoice, _ = Invoice.objects.get_or_create(order=order, defaults={"total_amount": total})
    invoice.status = "paid"
    invoice.paid_at = timezone.now()
    invoice.save()

    # Free the table
    order.table.status = "free"
    order.table.assigned_customer = None
    order.table.save()


class Command(BaseCommand):
    help = "Simulate orders flowing through the restaurant system"

    def add_arguments(self, parser):
        parser.add_argument("--orders", type=int, default=20, help="Number of orders to create")
        parser.add_argument("--interval", type=float, default=0.0, help="Seconds between orders")
        parser.add_argument("--infinite", action="store_true", help="Run indefinitely")

    def handle(self, *args, **options):
        customers = list(User.objects.filter(role="customer"))
        menu_items = list(MenuItem.objects.filter(available=True))

        if not customers:
            self.stdout.write(
                self.style.ERROR("No customer accounts found. Run seed_demo_restaurant first.")
            )
            return
        if not menu_items:
            self.stdout.write(
                self.style.ERROR("No menu items found. Run seed_demo_menu first.")
            )
            return

        target = options["orders"]
        interval = options["interval"]
        infinite = options["infinite"]
        count = 0

        self.stdout.write(
            f"Starting simulation: {'infinite' if infinite else target} orders, "
            f"{interval}s interval\n"
        )

        try:
            while infinite or count < target:
                customer = random.choice(customers)
                table = _get_or_prepare_table(customer)

                if not table:
                    self.stdout.write("  No free tables, skipping...")
                    if interval > 0:
                        time.sleep(interval)
                    continue

                # Check no active order
                if Order.objects.filter(
                    customer=customer, status__in=["pending", "preparing", "ready"]
                ).exists():
                    if interval > 0:
                        time.sleep(interval)
                    continue

                order = _create_order(customer, table, menu_items)
                _advance_order(order)

                count += 1
                total = sum(i.quantity * i.price_at_order for i in order.items.all())
                self.stdout.write(
                    f"  [{count}] Order #{order.id} — {customer.email} "
                    f"— Table {table.table_number} — €{total:.2f} — paid"
                )

                if interval > 0:
                    time.sleep(interval)

        except KeyboardInterrupt:
            pass

        self.stdout.write(self.style.SUCCESS(f"\nSimulation complete. Created {count} orders."))
