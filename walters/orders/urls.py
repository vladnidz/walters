from django.urls import include
from django.urls import path
from rest_framework.routers import DefaultRouter

from walters.orders.views import OrderViewSet
from walters.orders.views import TableViewSet

router = DefaultRouter()
router.register(r"orders", OrderViewSet, basename="order")
router.register(r"tables", TableViewSet, basename="table")

urlpatterns = [
    path("", include(router.urls)),
]
