from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from walters.orders.models import Table

User = get_user_model()

STAFF = [
    {
        "email": "manager@restaurant.com",
        "username": "manager",
        "name": "Alex Manager",
        "role": "manager",
        "password": "demo1234",
    },
    {
        "email": "waiter1@restaurant.com",
        "username": "waiter1",
        "name": "Maria Waiter",
        "role": "waiter",
        "password": "demo1234",
    },
    {
        "email": "waiter2@restaurant.com",
        "username": "waiter2",
        "name": "John Waiter",
        "role": "waiter",
        "password": "demo1234",
    },
    {
        "email": "kitchen1@restaurant.com",
        "username": "kitchen1",
        "name": "Chef Ivan",
        "role": "kitchen_staff",
        "password": "demo1234",
    },
    {
        "email": "kitchen2@restaurant.com",
        "username": "kitchen2",
        "name": "Chef Anna",
        "role": "kitchen_staff",
        "password": "demo1234",
    },
]

CUSTOMERS = [
    {
        "email": f"customer{i}@test.com",
        "username": f"customer{i}",
        "name": f"Customer {i}",
        "role": "customer",
        "password": "demo1234",
    }
    for i in range(1, 6)
]


class Command(BaseCommand):
    help = (
        "Seed demo restaurant accounts (staff + customers) and ensure 10 tables exist"
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset-tables",
            action="store_true",
            help="Free all occupied tables before seeding",
        )

    def handle(self, *args, **options):
        if options["reset_tables"]:
            freed = Table.objects.filter(
                status__in=["occupied", "awaiting_delivery"]
            ).update(
                status="free",
                assigned_customer=None,
            )
            self.stdout.write(self.style.WARNING(f"Freed {freed} occupied tables"))

        # Ensure 10 tables
        for i in range(1, 11):
            Table.objects.get_or_create(table_number=i, defaults={"status": "free"})
        self.stdout.write("Tables 1-10 ready")

        # Create staff and customers
        for account in STAFF + CUSTOMERS:
            user, created = User.objects.get_or_create(
                email=account["email"],
                defaults={
                    "name": account["name"],
                    "role": account["role"],
                    "username": account["username"],
                },
            )
            if created:
                user.set_password(account["password"])
                user.save()
                message = (
                    f"  Created {account['role']}: {account['email']} "
                    f"(@{account['username']})"
                )
                self.stdout.write(self.style.SUCCESS(message))
            else:
                if not user.username:
                    user.username = account["username"]
                    user.save(update_fields=["username"])
                self.stdout.write(
                    f"  Already exists: {account['email']} (@{user.username})"
                )

        self.stdout.write(
            self.style.SUCCESS("\nDemo restaurant seeded. All passwords: demo1234")
        )
        self.stdout.write("\nAccounts summary:")
        self.stdout.write("  manager@restaurant.com  — Manager")
        self.stdout.write("  waiter1@restaurant.com  — Waiter")
        self.stdout.write("  waiter2@restaurant.com  — Waiter")
        self.stdout.write("  kitchen1@restaurant.com — Kitchen Staff")
        self.stdout.write("  kitchen2@restaurant.com — Kitchen Staff")
        self.stdout.write("  customer1-5@test.com    — Customers")
