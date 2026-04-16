from rest_framework.routers import DefaultRouter

from walters.menu.views import MenuItemViewSet

router = DefaultRouter()
router.register("", MenuItemViewSet, basename="menu")

urlpatterns = router.urls
