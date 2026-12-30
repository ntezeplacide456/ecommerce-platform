from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit_logs.services import create_audit_log
from apps.authorization.models import Role
from apps.authorization.services import has_business_permission, invalidate_business_permissions
from apps.businesses.models import Business

from .models import BusinessInvitation, BusinessMembership
from .serializers import InvitationSerializer, MemberSerializer
from .tasks import send_invitation_email


class MemberListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "member.view"):
            raise PermissionDenied("Not authorized to view members.")
        members = (
            BusinessMembership.objects.filter(business=business)
            .exclude(status=BusinessMembership.Status.REMOVED)
            .select_related("user", "role")
            .order_by("-created_at")
        )
        return Response(MemberSerializer(members, many=True).data)


class MemberDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _owner_count(self, business):
        return BusinessMembership.objects.filter(
            business=business,
            status=BusinessMembership.Status.ACTIVE,
            role__name="BUSINESS_OWNER",
        ).count()

    @transaction.atomic
    def patch(self, request, business_id, member_id):
        business = get_object_or_404(Business, pk=business_id)
        member = get_object_or_404(
            BusinessMembership,
            pk=member_id,
            business=business,
        )
        if not has_business_permission(request.user, business, "member.update"):
            raise PermissionDenied("Not authorized to update members.")
        is_owner = member.role.name == "BUSINESS_OWNER"
        status_requested = request.data.get("status")
        role_id = request.data.get("role_id")

        if is_owner and status_requested in (
            BusinessMembership.Status.SUSPENDED,
            BusinessMembership.Status.REMOVED,
        ):
            if self._owner_count(business) <= 1:
                raise PermissionDenied(
                    "The last active business owner cannot be suspended or removed."
                )

        if role_id:
            role = get_object_or_404(Role, pk=role_id, business=business)
            if role.name == "BUSINESS_OWNER" and not has_business_permission(
                request.user, business, "role.assign"
            ):
                raise PermissionDenied("Not authorized to assign the owner role.")
            if not has_business_permission(request.user, business, "role.assign"):
                raise PermissionDenied("Not authorized to assign roles.")
            member.role = role

        if status_requested:
            if status_requested not in BusinessMembership.Status.values:
                raise ValidationError({"status": "Invalid membership status."})
            member.status = status_requested
            if status_requested == BusinessMembership.Status.ACTIVE:
                member.joined_at = member.joined_at or timezone.now()
        previous_role = str(member.role_id)
        member.save()
        invalidate_business_permissions(member.user_id, business.id)
        create_audit_log(
            actor=request.user,
            business=business,
            action="membership.updated",
            target=member,
            previous={"role_id": previous_role},
            new={"role_id": str(member.role_id), "status": member.status},
            request=request,
        )
        return Response(MemberSerializer(member).data)

    @transaction.atomic
    def delete(self, request, business_id, member_id):
        business = get_object_or_404(Business, pk=business_id)
        member = get_object_or_404(
            BusinessMembership,
            pk=member_id,
            business=business,
        )
        if not has_business_permission(request.user, business, "member.remove"):
            raise PermissionDenied("Not authorized to remove members.")
        if member.role.name == "BUSINESS_OWNER" and self._owner_count(business) <= 1:
            raise PermissionDenied("The last active business owner cannot be removed.")
        member.status = BusinessMembership.Status.REMOVED
        member.save(update_fields=["status", "updated_at"])
        invalidate_business_permissions(member.user_id, business.id)
        create_audit_log(
            actor=request.user,
            business=business,
            action="membership.removed",
            target=member,
            previous={"status": "ACTIVE"},
            new={"status": "REMOVED"},
            request=request,
        )
        return Response(status=204)


class InvitationListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "member.view"):
            raise PermissionDenied("Not authorized to view invitations.")
        invitations = BusinessInvitation.objects.filter(business=business).order_by("-created_at")
        return Response(InvitationSerializer(invitations, many=True).data)

    @transaction.atomic
    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "member.invite"):
            raise PermissionDenied("Not authorized to invite members.")
        serializer = InvitationSerializer(
            data=request.data,
            context={"request": request, "business": business},
        )
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        role = serializer.validated_data["role_id"]
        if role.permissions.filter(is_platform_permission=True).exists():
            raise PermissionDenied("Platform permissions cannot be assigned to business roles.")
        if not has_business_permission(request.user, business, "role.assign"):
            raise PermissionDenied("Not authorized to delegate roles.")
        if BusinessMembership.objects.filter(
            business=business,
            user__email__iexact=email,
            status=BusinessMembership.Status.ACTIVE,
        ).exists():
            raise ValidationError({"email": "This user is already an active member."})
        if BusinessInvitation.objects.filter(
            business=business,
            email__iexact=email,
            status=BusinessInvitation.Status.PENDING,
            expires_at__gt=timezone.now(),
        ).exists():
            raise ValidationError({"email": "An active invitation already exists."})
        invitation, raw_token = BusinessInvitation.issue(
            business=business,
            email=email,
            role=role,
            invited_by=request.user,
        )
        send_invitation_email.delay(email, business.name, raw_token)
        create_audit_log(
            actor=request.user,
            business=business,
            action="membership.invited",
            target=invitation,
            new={"email": email, "role_id": str(role.id)},
            request=request,
        )
        return Response(InvitationSerializer(invitation).data, status=201)


class InvitationAcceptView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, token):
        hashed = BusinessInvitation.hash_token(token)
        invitation = (
            BusinessInvitation.objects.select_for_update()
            .select_related("business", "role")
            .filter(token_hash=hashed)
            .first()
        )
        if not invitation or not invitation.is_usable():
            raise ValidationError({"detail": "Invitation is invalid, expired, or already used."})
        if invitation.email.lower() != request.user.email.lower():
            raise PermissionDenied("This invitation belongs to another email address.")
        if not request.user.email_verified:
            raise PermissionDenied("Verify your email before accepting an invitation.")
        if BusinessMembership.objects.filter(
            business=invitation.business,
            user=request.user,
            status=BusinessMembership.Status.ACTIVE,
        ).exists():
            raise ValidationError({"detail": "This user is already an active member."})
        membership, _ = BusinessMembership.objects.update_or_create(
            business=invitation.business,
            user=request.user,
            defaults={
                "role": invitation.role,
                "status": BusinessMembership.Status.ACTIVE,
                "invited_by": invitation.invited_by,
                "joined_at": timezone.now(),
            },
        )
        invitation.status = BusinessInvitation.Status.ACCEPTED
        invitation.accepted_at = timezone.now()
        invitation.save(update_fields=["status", "accepted_at"])
        invalidate_business_permissions(request.user.id, invitation.business.id)
        create_audit_log(
            actor=request.user,
            business=invitation.business,
            action="membership.invitation.accepted",
            target=membership,
            new={"role_id": str(invitation.role_id)},
            request=request,
        )
        return Response({"detail": "Invitation accepted."})


class InvitationDeclineView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, token):
        hashed = BusinessInvitation.hash_token(token)
        invitation = BusinessInvitation.objects.filter(token_hash=hashed).first()
        if not invitation or not invitation.is_usable():
            raise ValidationError({"detail": "Invitation is invalid, expired, or already used."})
        if invitation.email.lower() != request.user.email.lower():
            raise PermissionDenied("This invitation belongs to another email address.")
        invitation.status = BusinessInvitation.Status.DECLINED
        invitation.save(update_fields=["status"])
        create_audit_log(
            actor=request.user,
            business=invitation.business,
            action="membership.invitation.declined",
            target=invitation,
            request=request,
        )
        return Response({"detail": "Invitation declined."})
