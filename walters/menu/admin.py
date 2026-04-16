from django.contrib import admin

from walters.menu.models import MenuItem
from walters.menu.models import PricingHistory
from walters.menu.models import PricingRule

admin.site.register(MenuItem)
admin.site.register(PricingRule)
admin.site.register(PricingHistory)
