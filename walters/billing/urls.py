from django.urls import path

from walters.billing.views import InvoiceDetailView
from walters.billing.views import InvoicePayView

urlpatterns = [
    path("invoice/<int:order_id>/", InvoiceDetailView.as_view()),
    path("invoice/<int:order_id>/pay/", InvoicePayView.as_view()),
]
