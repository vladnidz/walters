from celery import shared_task

from .simulation import create_simulated_orders


@shared_task(bind=True)
def run_demo_simulation(_self, orders=100, interval=0.25):
    created = create_simulated_orders(order_count=orders, interval=interval)
    return {"orders_created": created}
