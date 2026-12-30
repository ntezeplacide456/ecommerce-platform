from rest_framework.permissions import BasePermission

from .services import has_platform_permission


class PlatformPermission(BasePermission):
    required_permission = None

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_active
            and has_platform_permission(request.user, getattr(view, "required_permission", None))
        )
