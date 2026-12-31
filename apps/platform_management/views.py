from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.authorization.permissions import PlatformPermission
from apps.authorization.services import has_platform_permission
from apps.businesses.models import Business
from apps.businesses.services import transition_business


class PlatformOverviewView(APIView):
    permission_classes = [IsAuthenticated, PlatformPermission]
    required_permission = "platform.metrics.view"

    def get(self, request):
        return Response(
            {
                "registered_users": User.objects.filter(is_active=True).count(),
                "total_businesses": Business.objects.count(),
                "pending_approvals": Business.objects.filter(
                    approval_status=Business.ApprovalStatus.PENDING
                ).count(),
                "approved_businesses": Business.objects.filter(
                    approval_status=Business.ApprovalStatus.APPROVED
                ).count(),
                "suspended_businesses": Business.objects.filter(
                    approval_status=Business.ApprovalStatus.SUSPENDED
                ).count(),
                "published_businesses": Business.objects.filter(
                    publication_status=Business.PublicationStatus.PUBLISHED
                ).count(),
            }
        )


class PlatformBusinessListView(APIView):
    permission_classes = [IsAuthenticated, PlatformPermission]
    required_permission = "platform.business.view_pending"

    def get(self, request):
        businesses = Business.objects.select_related("owner").order_by("-created_at")[:100]
        return Response(
            [
                {
                    "id": str(item.id),
                    "name": item.name,
                    "slug": item.slug,
                    "approval_status": item.approval_status,
                    "publication_status": item.publication_status,
                    "country": item.country,
                }
                for item in businesses
            ]
        )


class PlatformPendingBusinessesView(PlatformBusinessListView):
    required_permission = "platform.business.view_pending"

    def get(self, request):
        businesses = (
            Business.objects.filter(approval_status=Business.ApprovalStatus.PENDING)
            .select_related("owner")
            .order_by("-submitted_at")[:100]
        )
        return Response(
            [
                {
                    "id": str(item.id),
                    "name": item.name,
                    "slug": item.slug,
                    "approval_status": item.approval_status,
                    "submitted_at": item.submitted_at,
                }
                for item in businesses
            ]
        )


class PlatformBusinessDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id):
        if not has_platform_permission(request.user, "platform.business.view_pending"):
            raise PermissionDenied("Not authorized.")
        business = get_object_or_404(Business, pk=business_id)
        return Response(
            {
                "id": str(business.id),
                "name": business.name,
                "slug": business.slug,
                "approval_status": business.approval_status,
                "publication_status": business.publication_status,
                "description": business.description,
                "contact_email": business.contact_email,
                "contact_phone": business.contact_phone,
                "country": business.country,
                "city": business.city,
                "address": business.address,
                "submitted_at": business.submitted_at,
                "reviewed_at": business.reviewed_at,
                "reviewed_by": str(business.reviewed_by_id) if business.reviewed_by_id else None,
                "rejection_reason": business.rejection_reason,
                "suspension_reason": business.suspension_reason,
                "owner": {
                    "id": str(business.owner_id),
                    "email": business.owner.email,
                    "first_name": business.owner.first_name,
                    "last_name": business.owner.last_name,
                },
            }
        )


class PlatformUsersView(APIView):
    permission_classes = [IsAuthenticated, PlatformPermission]
    required_permission = "platform.user.view_limited"

    def get(self, request):
        users = User.objects.filter(is_active=True).order_by("-date_joined")[:100]
        return Response(
            [
                {
                    "id": str(item.id),
                    "email": item.email,
                    "first_name": item.first_name,
                    "last_name": item.last_name,
                    "email_verified": item.email_verified,
                }
                for item in users
            ]
        )


class PlatformTransitionView(APIView):
    permission_classes = [IsAuthenticated]
    target_status = None
    required_permission = None

    def post(self, request, business_id):
        if not has_platform_permission(request.user, self.required_permission):
            raise PermissionDenied("Not authorized.")
        business = get_object_or_404(Business, pk=business_id)
        reason = request.data.get("reason", "")
        if not isinstance(reason, str):
            raise ValidationError({"reason": "Reason must be a string."})
        if self.target_status in {"reject", "suspend"} and not reason.strip():
            raise ValidationError({"reason": "A reason is required for this action."})
        business = transition_business(
            reviewer=request.user,
            business=business,
            target_status=self.target_status,
            reason=reason.strip(),
            request=request,
        )
        return Response(
            {
                "id": str(business.id),
                "approval_status": business.approval_status,
                "publication_status": business.publication_status,
            }
        )


class PlatformApproveView(PlatformTransitionView):
    target_status = "approve"
    required_permission = "platform.business.approve"


class PlatformRejectView(PlatformTransitionView):
    target_status = "reject"
    required_permission = "platform.business.reject"


class PlatformSuspendView(PlatformTransitionView):
    target_status = "suspend"
    required_permission = "platform.business.suspend"


class PlatformReinstateView(PlatformTransitionView):
    target_status = "reinstate"
    required_permission = "platform.business.reinstate"
