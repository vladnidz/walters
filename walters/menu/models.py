from django.conf import settings
from django.db import models


class MenuItem(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    category = models.CharField(max_length=100)
    image_url = models.URLField(max_length=500, blank=True)
    available = models.BooleanField(default=True)
    popularity = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category", "name"]

    def __str__(self):
        return self.name


class PricingRule(models.Model):
    demand_threshold = models.PositiveIntegerField()
    multiplier = models.DecimalField(max_digits=4, decimal_places=2, default=1.0)
    time_start = models.TimeField(null=True, blank=True)
    time_end = models.TimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pricing_rules",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Rule {self.id} (> {self.demand_threshold} orders)"


class PricingHistory(models.Model):
    item = models.ForeignKey(
        MenuItem,
        on_delete=models.CASCADE,
        related_name="pricing_history",
    )
    price = models.DecimalField(max_digits=10, decimal_places=2)
    rule = models.ForeignKey(
        PricingRule, on_delete=models.SET_NULL, null=True, blank=True
    )
    applied_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-applied_at"]
        indexes = [models.Index(fields=["applied_at"])]

    def __str__(self):
        return f"{self.item.name} -> {self.price}"
