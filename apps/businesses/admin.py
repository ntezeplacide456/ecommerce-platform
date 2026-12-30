# from django.contrib import admin

# from .models import Business
# from .services import transition_business


# @admin.register(Business)
# class BusinessAdmin(admin.ModelAdmin):
#     list_display = (
#         "name",
#         "slug",
#         "owner",
#         "approval_status",
#         "publication_status",
#         "created_at",
#     )
#     list_filter = ("approval_status", "publication_status", "country")
#     search_fields = ("name", "slug", "contact_email", "owner__email")
#     readonly_fields = (
#         "id",
#         "slug",
#         "submitted_at",
#         "reviewed_at",
#         "reviewed_by",
#         "rejection_reason",
#         "suspended_at",
#         "suspension_reason",
#         "created_at",
#         "updated_at",
#     )
#     actions = ("approve_selected", "reject_selected")

#     @admin.action(description="Approve selected pending businesses")
#     def approve_selected(self, request, queryset):
#         for business in queryset.filter(approval_status=Business.ApprovalStatus.PENDING):
#             transition_business(
#                 reviewer=request.user,
#                 business=business,
#                 target_status="approve",
#                 request=request,
#             )

#     @admin.action(description="Reject selected pending businesses")
#     def reject_selected(self, request, queryset):
#         for business in queryset.filter(approval_status=Business.ApprovalStatus.PENDING):
#             transition_business(
#                 reviewer=request.user,
#                 business=business,
#                 target_status="reject",
#                 reason="Rejected from Django Admin",
#                 request=request,
#             )
from django.contrib import admin, messages
from django.db import IntegrityError

from .models import Business
from .services import transition_business


@admin.register(Business)
class BusinessAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "slug",
        "owner",
        "approval_status",
        "publication_status",
        "created_at",
    )
    list_filter = ("approval_status", "publication_status", "country")
    search_fields = ("name", "slug", "contact_email", "owner__email")
    readonly_fields = (
        "id",
        "slug",
        "submitted_at",
        "reviewed_at",
        "reviewed_by",
        "rejection_reason",
        "suspended_at",
        "suspension_reason",
        "created_at",
        "updated_at",
    )
    actions = ("approve_selected", "reject_selected")

    def save_model(self, request, obj, form, change):
        try:
            super().save_model(request, obj, form, change)
        except IntegrityError as exc:
            if "businesses_business_slug_key" in str(exc):
                self.message_user(
                    request,
                    "Could not generate a unique slug for this business name. Try a slightly different name.",
                    level=messages.ERROR,
                )
                return
            raise

    @admin.action(description="Approve selected pending businesses")
    def approve_selected(self, request, queryset):
        for business in queryset.filter(approval_status=Business.ApprovalStatus.PENDING):
            transition_business(
                reviewer=request.user,
                business=business,
                target_status="approve",
                request=request,
            )

    @admin.action(description="Reject selected pending businesses")
    def reject_selected(self, request, queryset):
        for business in queryset.filter(approval_status=Business.ApprovalStatus.PENDING):
            transition_business(
                reviewer=request.user,
                business=business,
                target_status="reject",
                reason="Rejected from Django Admin",
                request=request,
            )