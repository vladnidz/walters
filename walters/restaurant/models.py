from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Category(models.Model):
    name = models.CharField(_("Name"), max_length=100, unique=True)
    slug = models.SlugField(unique=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = _("Category")
        verbose_name_plural = _("Categories")
        ordering = ["display_order", "name"]

    def __str__(self) -> str:
        return self.name


class MenuItem(models.Model):
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="items",
    )
    name = models.CharField(_("Name"), max_length=200)
    description = models.TextField(_("Description"), blank=True)
    base_price = models.DecimalField(_("Base Price"), max_digits=8, decimal_places=2)
    current_price = models.DecimalField(
        _("Current Price"), max_digits=8, decimal_places=2
    )
    image = models.ImageField(
        _("Image"), upload_to="menu/", blank=True, null=True
    )
    is_available = models.BooleanField(_("Available"), default=True)
    ingredients = models.TextField(_("Ingredients"), blank=True)
    allergens = models.TextField(_("Allergens"), blank=True)
    # Popularity tracking for dynamic pricing
    order_count_today = models.PositiveIntegerField(default=0)
    order_count_total = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Menu Item")
        verbose_name_plural = _("Menu Items")
        ordering = ["category", "name"]

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        if not self.pk and not self.current_price:
            self.current_price = self.base_price
        super().save(*args, **kwargs)


class Table(models.Model):
    class Status(models.TextChoices):
        FREE = "free", _("Free")
        OCCUPIED = "occupied", _("Occupied")
        RESERVED = "reserved", _("Reserved")

    number = models.PositiveIntegerField(_("Table Number"), unique=True)
    capacity = models.PositiveIntegerField(_("Capacity"), default=4)
    status = models.CharField(
        _("Status"), max_length=20, choices=Status.choices, default=Status.FREE
    )
    assigned_waiter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_tables",
        limit_choices_to={"role": "waiter"},
    )

    class Meta:
        verbose_name = _("Table")
        verbose_name_plural = _("Tables")
        ordering = ["number"]

    def __str__(self) -> str:
        return f"Table {self.number}"


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        PREPARING = "preparing", _("Preparing")
        READY = "ready", _("Ready")
        DELIVERED = "delivered", _("Delivered")
        COMPLETED = "completed", _("Completed")
        CANCELLED = "cancelled", _("Cancelled")

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
        limit_choices_to={"role": "customer"},
    )
    table = models.ForeignKey(
        Table, on_delete=models.PROTECT, related_name="orders"
    )
    status = models.CharField(
        _("Status"),
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    special_requests = models.TextField(_("Special Requests"), blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    total_price = models.DecimalField(
        _("Total Price"), max_digits=10, decimal_places=2, default=Decimal("0.00")
    )

    class Meta:
        verbose_name = _("Order")
        verbose_name_plural = _("Orders")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Order #{self.pk} – Table {self.table.number}"

    def calculate_total(self) -> Decimal:
        total = sum(item.subtotal for item in self.items.all())
        self.total_price = total
        self.save(update_fields=["total_price"])
        return total


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    menu_item = models.ForeignKey(
        MenuItem, on_delete=models.PROTECT, related_name="order_items"
    )
    quantity = models.PositiveIntegerField(_("Quantity"), default=1)
    unit_price = models.DecimalField(
        _("Unit Price"), max_digits=8, decimal_places=2
    )  # locked at order time
    notes = models.CharField(_("Notes"), max_length=255, blank=True)

    class Meta:
        verbose_name = _("Order Item")
        verbose_name_plural = _("Order Items")

    def __str__(self) -> str:
        return f"{self.quantity}× {self.menu_item.name}"

    @property
    def subtotal(self) -> Decimal:
        return self.unit_price * self.quantity


class Invoice(models.Model):
    class Status(models.TextChoices):
        UNPAID = "unpaid", _("Unpaid")
        PAID = "paid", _("Paid")

    table = models.ForeignKey(Table, on_delete=models.PROTECT, related_name="invoices")
    orders = models.ManyToManyField(Order, related_name="invoices")
    total_amount = models.DecimalField(
        _("Total Amount"), max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    status = models.CharField(
        _("Payment Status"),
        max_length=20,
        choices=Status.choices,
        default=Status.UNPAID,
    )
    issued_at = models.DateTimeField(default=timezone.now)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = _("Invoice")
        verbose_name_plural = _("Invoices")
        ordering = ["-issued_at"]

    def __str__(self) -> str:
        return f"Invoice #{self.pk} – Table {self.table.number}"


class PricingRule(models.Model):
    """Dynamic pricing configuration set by managers."""

    name = models.CharField(_("Rule Name"), max_length=100)
    is_active = models.BooleanField(_("Active"), default=True)
    # Increase price by this % when order_count_today >= high_demand_threshold
    high_demand_threshold = models.PositiveIntegerField(
        _("High Demand Threshold (orders/day)"), default=10
    )
    high_demand_increase_pct = models.DecimalField(
        _("Price Increase % on High Demand"),
        max_digits=5,
        decimal_places=2,
        default=Decimal("15.00"),
    )
    # Decrease price by this % when order_count_today <= low_demand_threshold
    low_demand_threshold = models.PositiveIntegerField(
        _("Low Demand Threshold (orders/day)"), default=2
    )
    low_demand_decrease_pct = models.DecimalField(
        _("Price Decrease % on Low Demand"),
        max_digits=5,
        decimal_places=2,
        default=Decimal("10.00"),
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Pricing Rule")
        verbose_name_plural = _("Pricing Rules")

    def __str__(self) -> str:
        return self.name


class PricingHistory(models.Model):
    menu_item = models.ForeignKey(
        MenuItem, on_delete=models.CASCADE, related_name="pricing_history"
    )
    old_price = models.DecimalField(max_digits=8, decimal_places=2)
    new_price = models.DecimalField(max_digits=8, decimal_places=2)
    reason = models.CharField(max_length=255, blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Pricing History")
        verbose_name_plural = _("Pricing Histories")
        ordering = ["-changed_at"]

    def __str__(self) -> str:
        return f"{self.menu_item.name}: {self.old_price} → {self.new_price}"
