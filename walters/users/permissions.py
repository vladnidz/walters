from rest_framework.permissions import BasePermission

from walters.users.models import UserRole


class HasRole(BasePermission):
    allowed_roles: tuple[str, ...] = ()

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in self.allowed_roles
        )


class IsManager(HasRole):
    allowed_roles = (UserRole.MANAGER,)


class IsKitchenStaff(HasRole):
    allowed_roles = (UserRole.KITCHEN_STAFF,)


class IsWaiter(HasRole):
    allowed_roles = (UserRole.WAITER,)


class IsCustomer(HasRole):
    allowed_roles = (UserRole.CUSTOMER,)


class IsWaiterOrManager(HasRole):
    allowed_roles = (UserRole.WAITER, UserRole.MANAGER)


class IsCustomerOrManager(HasRole):
    allowed_roles = (UserRole.CUSTOMER, UserRole.MANAGER)


class IsKitchenStaffOrWaiter(HasRole):
    allowed_roles = (UserRole.KITCHEN_STAFF, UserRole.WAITER)
