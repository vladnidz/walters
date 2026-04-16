from django.conf import settings
from django.db import models

from walters.menu.models import MenuItem


class TableStatus(models.TextChoices):
    FREE = "free", "free"
    OCCUPIED = "occupied", "occupied"
    AWAITING_DELIVERY = "awaiting_delivery", "awaiting_delivery"


class OrderStatus(models.TextChoices):
    PENDING = "pending", "pending"
    PREPARING = "preparing", "preparing"
    READY = "ready", "ready"
    DELIVERED = "delivered", "delivered"


class Table(models.Model):
    table_number = models.IntegerField(unique=True)
    status = models.CharField(
        max_length=20,
        choices=TableStatus.choices,
        default=TableStatus.FREE,
    )
    assigned_customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_tables",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["table_number"]
        indexes = [models.Index(fields=["status"])]

    def __str__(self):
        return f"Table {self.table_number}"


class Order(models.Model):
    table = models.ForeignKey(Table, on_delete=models.PROTECT, related_name="orders")
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )
    status = models.CharField(
        max_length=20,
        choices=OrderStatus.choices,
        default=OrderStatus.PENDING,
    )
    special_requests = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["customer"]),
        ]

    def __str__(self):
        return f"Order {self.id} for Table {self.table.table_number}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    menu_item = models.ForeignKey(
        MenuItem, on_delete=models.PROTECT, related_name="order_items"
    )
    quantity = models.PositiveIntegerField()
    price_at_order = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        indexes = [models.Index(fields=["order"])]

    def __str__(self):
        return f"{self.quantity}x {self.menu_item.name}"
