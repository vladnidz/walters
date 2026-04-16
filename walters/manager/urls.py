from django.urls import path
from rest_framework.routers import DefaultRouter

from walters.billing.views import ManagerInvoiceListView
from walters.manager.views import AnalyticsView
from walters.manager.views import PricingRuleViewSet

router = DefaultRouter()
router.register("pricing", PricingRuleViewSet, basename="manager-pricing")

urlpatterns = [
    path("analytics/", AnalyticsView.as_view()),
    path("invoices/", ManagerInvoiceListView.as_view()),
    *router.urls,
]
