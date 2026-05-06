from django.urls import path

from .views import InvoiceView
from .views import PayInvoiceView

app_name = "billing"

urlpatterns = [
    path("invoice/<int:order_id>/", InvoiceView.as_view(), name="invoice"),
    path("invoice/<int:order_id>/pay/", PayInvoiceView.as_view(), name="pay-invoice"),
]
