from django import forms
from django.utils.translation import gettext_lazy as _

from .models import Category
from .models import MenuItem
from .models import PricingRule


class MenuItemForm(forms.ModelForm):
    class Meta:
        model = MenuItem
        fields = [
            "category",
            "name",
            "description",
            "base_price",
            "image",
            "is_available",
            "ingredients",
            "allergens",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "ingredients": forms.Textarea(attrs={"rows": 2}),
            "allergens": forms.Textarea(attrs={"rows": 2}),
        }


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "slug", "display_order"]


class PricingRuleForm(forms.ModelForm):
    class Meta:
        model = PricingRule
        fields = [
            "name",
            "is_active",
            "high_demand_threshold",
            "high_demand_increase_pct",
            "low_demand_threshold",
            "low_demand_decrease_pct",
        ]
        help_texts = {
            "high_demand_threshold": _("Orders per day above which price increases"),
            "high_demand_increase_pct": _("Percentage to increase price (e.g. 15 = +15%)"),
            "low_demand_threshold": _("Orders per day below which price decreases"),
            "low_demand_decrease_pct": _("Percentage to decrease price (e.g. 10 = -10%)"),
        }
