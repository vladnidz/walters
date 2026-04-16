from typing import ClassVar

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from .managers import UserManager


class UserRole(models.TextChoices):
    CUSTOMER = "customer", "Customer"
    KITCHEN_STAFF = "kitchen_staff", "Kitchen Staff"
    WAITER = "waiter", "Waiter"
    MANAGER = "manager", "Manager"


class User(AbstractUser):
    name = models.CharField(_("Name of User"), blank=True, max_length=255)
    first_name = None  # type: ignore[assignment]
    last_name = None  # type: ignore[assignment]
    email = models.EmailField(_("email address"), unique=True)
    phone = models.CharField(max_length=20, blank=True)
    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.CUSTOMER,
    )

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = ["email"]

    objects: ClassVar[UserManager] = UserManager()

    def get_absolute_url(self) -> str:
        return reverse("users:detail", kwargs={"pk": self.id})

    @property
    def redirect_url(self) -> str:
        role_to_url = {
            UserRole.CUSTOMER: "/menu",
            UserRole.KITCHEN_STAFF: "/kitchen",
            UserRole.WAITER: "/waiter",
            UserRole.MANAGER: "/manager",
        }
        return role_to_url[self.role]
