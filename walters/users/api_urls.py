from django.urls import path

from walters.users.api_views import LoginView
from walters.users.api_views import LogoutView
from walters.users.api_views import MeView
from walters.users.api_views import RegisterView

app_name = "api-auth"

urlpatterns = [
    path("register/", RegisterView.as_view()),
    path("login/", LoginView.as_view()),
    path("logout/", LogoutView.as_view()),
    path("me/", MeView.as_view()),
]
