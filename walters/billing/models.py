from django.db import models

from walters.orders.models import Order


class Invoice(models.Model):
    STATUS_CHOICES = [
        ("pending", "pending"),
        ("paid", "paid"),
    ]
    order = models.OneToOneField(
        Order, on_delete=models.PROTECT, related_name="invoice"
    )
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Invoice {self.id} for Order {self.order_id}"
