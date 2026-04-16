from django.urls import path

from walters.users.api_views import ManagerStaffCreateView

urlpatterns = [
    path("", ManagerStaffCreateView.as_view()),
]
