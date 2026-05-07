from django.urls import path

from .views import AnalyticsView
from .views import InvoiceListView
from .views import PricingRuleDeleteView
from .views import PricingRuleListCreateView
from .views import SimulationLiveView
from .views import SimulationResetView
from .views import SimulationStartView
from .views import SimulationStatusView
from .views import SimulationStopView
from .views import StaffCreateView

app_name = "manager"

urlpatterns = [
    path("analytics/", AnalyticsView.as_view(), name="analytics"),
    path("staff/", StaffCreateView.as_view(), name="staff-create"),
    path("invoices/", InvoiceListView.as_view(), name="invoices"),
    path("pricing/", PricingRuleListCreateView.as_view(), name="pricing-list"),
    path("pricing/<int:pk>/", PricingRuleDeleteView.as_view(), name="pricing-delete"),
    path("simulation/live/", SimulationLiveView.as_view(), name="simulation-live"),
    path("simulation/start/", SimulationStartView.as_view(), name="simulation-start"),
    path("simulation/stop/", SimulationStopView.as_view(), name="simulation-stop"),
    path(
        "simulation/status/", SimulationStatusView.as_view(), name="simulation-status"
    ),
    path("simulation/reset/", SimulationResetView.as_view(), name="simulation-reset"),
]
