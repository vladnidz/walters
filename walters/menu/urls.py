from django.urls import path

from .views import MenuItemDetailView
from .views import MenuItemListView
from .views import RecommendationsView

urlpatterns = [
    path("", MenuItemListView.as_view(), name="menu-list"),
    path("recommendations/", RecommendationsView.as_view(), name="recommendations"),
    path("<int:pk>/", MenuItemDetailView.as_view(), name="menu-detail"),
]
