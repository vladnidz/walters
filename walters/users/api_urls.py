from django.urls import path

from .api_views import LoginView
from .api_views import LogoutView
from .api_views import MeView
from .api_views import RegisterView

app_name = "api-auth"

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", LoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("me/", MeView.as_view(), name="me"),
]
