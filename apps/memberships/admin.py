from django.contrib import admin

from .models import BusinessInvitation, BusinessMembership


@admin.register(BusinessMembership)
class BusinessMembershipAdmin(admin.ModelAdmin):
    list_display = ("business", "user", "role", "status", "joined_at")
    list_filter = ("status",)
    search_fields = ("business__name", "user__email", "role__name")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(BusinessInvitation)
class BusinessInvitationAdmin(admin.ModelAdmin):
    list_display = ("business", "email", "role", "status", "expires_at", "created_at")
    list_filter = ("status",)
    search_fields = ("business__name", "email")
    readonly_fields = ("token_hash", "expires_at", "accepted_at", "created_at")
