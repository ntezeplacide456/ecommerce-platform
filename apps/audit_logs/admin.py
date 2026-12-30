from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("action", "actor", "business", "target_type", "created_at")
    list_filter = ("action", "created_at")
    search_fields = ("action", "target_id", "request_id")
    readonly_fields = (
        "actor",
        "business",
        "action",
        "target_type",
        "target_id",
        "previous_values",
        "new_values",
        "request_id",
        "ip_address",
        "user_agent",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request):
        return False
