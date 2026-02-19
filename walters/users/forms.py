from allauth.account.forms import SignupForm
from allauth.socialaccount.forms import SignupForm as SocialSignupForm
from django import forms
from django.contrib.auth import forms as admin_forms
from django.forms import EmailField
from django.utils.translation import gettext_lazy as _

from .models import User


class UserAdminChangeForm(admin_forms.UserChangeForm):
    class Meta(admin_forms.UserChangeForm.Meta):  # type: ignore[name-defined]
        model = User
        field_classes = {"email": EmailField}


class UserAdminCreationForm(admin_forms.AdminUserCreationForm):
    """
    Form for User Creation in the Admin Area.
    To change user signup, see UserSignupForm and UserSocialSignupForm.
    """

    class Meta(admin_forms.UserCreationForm.Meta):  # type: ignore[name-defined]
        model = User
        fields = ("email",)
        field_classes = {"email": EmailField}
        error_messages = {
            "email": {"unique": _("This email has already been taken.")},
        }


class UserSignupForm(SignupForm):
    """
    Form that will be rendered on a user sign up section/screen.
    Default fields will be added automatically.
    Check UserSocialSignupForm for accounts created from social.
    """

    name = forms.CharField(max_length=255, required=False, label=_("Full Name"))
    phone_number = forms.CharField(max_length=30, required=False, label=_("Phone Number"))

    def save(self, request):
        user = super().save(request)
        user.name = self.cleaned_data.get("name", "")
        user.phone_number = self.cleaned_data.get("phone_number", "")
        user.save()
        return user


class UserSocialSignupForm(SocialSignupForm):
    """
    Renders the form when user has signed up using social accounts.
    Default fields will be added automatically.
    See UserSignupForm otherwise.
    """


class StaffCreationForm(forms.ModelForm):
    """Form for managers to create staff accounts."""

    password = forms.CharField(widget=forms.PasswordInput, label=_("Password"))

    class Meta:
        model = User
        fields = ("email", "name", "role", "password")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Managers can only create non-customer roles
        self.fields["role"].choices = [
            (User.Role.KITCHEN, _("Kitchen Staff")),
            (User.Role.WAITER, _("Waiter")),
            (User.Role.MANAGER, _("Manager")),
        ]

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user
