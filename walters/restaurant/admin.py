from django.contrib import admin

from .models import Category
from .models import Invoice
from .models import MenuItem
from .models import Order
from .models import OrderItem
from .models import PricingHistory
from .models import PricingRule
from .models import Table


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "display_order"]
    prepopulated_fields = {"slug": ("name",)}


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ["subtotal"]


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "category",
        "base_price",
        "current_price",
        "is_available",
        "order_count_today",
    ]
    list_filter = ["category", "is_available"]
    search_fields = ["name", "description"]


@admin.register(Table)
class TableAdmin(admin.ModelAdmin):
    list_display = ["number", "capacity", "status", "assigned_waiter"]
    list_filter = ["status"]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["id", "table", "customer", "status", "total_price", "created_at"]
    list_filter = ["status"]
    inlines = [OrderItemInline]


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ["id", "table", "total_amount", "status", "issued_at", "paid_at"]
    list_filter = ["status"]


@admin.register(PricingRule)
class PricingRuleAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "is_active",
        "high_demand_threshold",
        "high_demand_increase_pct",
        "low_demand_threshold",
        "low_demand_decrease_pct",
    ]


@admin.register(PricingHistory)
class PricingHistoryAdmin(admin.ModelAdmin):
    list_display = ["menu_item", "old_price", "new_price", "reason", "changed_at"]
    readonly_fields = ["changed_at"]
