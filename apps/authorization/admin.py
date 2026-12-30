# from django.contrib import admin

# from .models import Permission, PlatformRole, Role


# @admin.register(Permission)
# class PermissionAdmin(admin.ModelAdmin):
#     list_display = ("code", "name", "is_platform_permission")
#     list_filter = ("is_platform_permission",)
#     search_fields = ("code", "name")
#     readonly_fields = ("code",)


# @admin.register(Role)
# class RoleAdmin(admin.ModelAdmin):
#     list_display = ("name", "business", "is_system")
#     list_filter = ("is_system",)
#     search_fields = ("name", "business__name")
#     filter_horizontal = ("permissions",)


# @admin.register(PlatformRole)
# class PlatformRoleAdmin(admin.ModelAdmin):
#     list_display = ("name",)
#     filter_horizontal = ("permissions", "users")
from django.contrib import admin, messages
from django.db import IntegrityError

from .models import Permission, PlatformRole, Role


@admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "is_platform_permission")
    list_filter = ("is_platform_permission",)
    search_fields = ("code", "name")
    readonly_fields = ("code",)

    def save_model(self, request, obj, form, change):
        try:
            super().save_model(request, obj, form, change)
        except IntegrityError as exc:
            if "authorization_permission_code_key" in str(exc):
                self.message_user(
                    request,
                    "Could not allocate a unique permission code. Try again or change the name.",
                    level=messages.ERROR,
                )
                return
            raise


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ("name", "business", "is_system")
    list_filter = ("is_system",)
    search_fields = ("name", "business__name")
    filter_horizontal = ("permissions",)


@admin.register(PlatformRole)
class PlatformRoleAdmin(admin.ModelAdmin):
    list_display = ("name",)
    filter_horizontal = ("permissions", "users")