from django.core.management.base import BaseCommand
from django.core.management.base import CommandError

from walters.manager.simulation import create_simulated_orders


class Command(BaseCommand):
    help = "Simulate orders flowing through the restaurant system"

    def add_arguments(self, parser):
        parser.add_argument(
            "--orders", type=int, default=20, help="Number of orders to create"
        )
        parser.add_argument(
            "--interval", type=float, default=0.0, help="Seconds between orders"
        )
        parser.add_argument("--infinite", action="store_true", help="Run indefinitely")

    def handle(self, *args, **options):
        target = options["orders"]
        interval = options["interval"]
        infinite = options["infinite"]

        self.stdout.write(
            f"Starting simulation: {'infinite' if infinite else target} orders, "
            f"{interval}s interval\n",
        )

        try:
            created = create_simulated_orders(
                order_count=target,
                interval=interval,
                infinite=infinite,
            )
        except RuntimeError as exc:
            raise CommandError(str(exc)) from exc

        self.stdout.write(
            self.style.SUCCESS(f"\nSimulation complete. Created {created} orders.")
        )
