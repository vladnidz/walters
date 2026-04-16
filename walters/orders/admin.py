from django.contrib import admin

from walters.orders.models import Order
from walters.orders.models import OrderItem
from walters.orders.models import Table

admin.site.register(Table)
admin.site.register(Order)
admin.site.register(OrderItem)
