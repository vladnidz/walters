from io import StringIO

import pytest
from django.core.management import call_command

from walters.users.models import User


@pytest.mark.django_db
class TestUserManager:
    def test_create_user(self):
        user = User.objects.create_user(
            username="john",
            email="john@example.com",
            password="something-r@nd0m!",  # noqa: S106
        )
        assert user.username == "john"
        assert user.email == "john@example.com"
        assert not user.is_staff
        assert not user.is_superuser
        assert user.check_password("something-r@nd0m!")
        assert user.role == "customer"

    def test_create_superuser(self):
        user = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="something-r@nd0m!",  # noqa: S106
        )
        assert user.username == "admin"
        assert user.email == "admin@example.com"
        assert user.is_staff
        assert user.is_superuser
        assert user.role == "manager"

    def test_create_superuser_uses_username(self):
        user = User.objects.create_superuser(
            username="test",
            email="test@example.com",
            password="something-r@nd0m!",  # noqa: S106
        )
        assert user.username == "test"


@pytest.mark.django_db
def test_createsuperuser_command():
    """Ensure createsuperuser command works with our custom manager."""
    out = StringIO()
    command_result = call_command(
        "createsuperuser",
        "--username",
        "henry",
        "--email",
        "henry@example.com",
        interactive=False,
        stdout=out,
    )

    assert command_result is None
    assert out.getvalue() == "Superuser created successfully.\n"
    user = User.objects.get(email="henry@example.com")
    assert user.username == "henry"
    assert not user.has_usable_password()
