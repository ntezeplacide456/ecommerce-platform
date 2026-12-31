from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import GenericAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit_logs.services import create_audit_log
from apps.authorization.models import Permission, Role
from apps.authorization.services import (
    has_business_permission,
    has_platform_permission,
    invalidate_business_role_permissions,
)
from .models import Business
from .serializers import BusinessCreateSerializer, BusinessSerializer, RoleSerializer
from .services import register_business, set_publication, submit_business, transition_business


class BusinessListCreateView(GenericAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = BusinessCreateSerializer

    def get(self, request):
        businesses = (
            Business.objects.filter(
                memberships__user=request.user,
                memberships__status="ACTIVE",
            )
            .distinct()
            .order_by("-created_at")
        )
        return Response(BusinessSerializer(businesses, many=True).data)

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        business = register_business(
            user=request.user,
            data=serializer.validated_data,
            request=request,
        )
        return Response(BusinessSerializer(business).data, status=status.HTTP_201_CREATED)


class BusinessDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_business(self, request, business_id, permission="business.view"):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, permission):
            raise PermissionDenied("You do not have permission to access this business.")
        return business

    def get(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not (
            has_business_permission(request.user, business, "business.view")
            or has_business_permission(request.user, business, "business.update")
        ):
            raise PermissionDenied("You do not have permission to view this business.")
        return Response(BusinessSerializer(business).data)

    def patch(self, request, business_id):
        business = self.get_business(request, business_id, "business.update")
        serializer = BusinessCreateSerializer(business, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        previous = {
            field: getattr(business, field)
            for field in serializer.validated_data
        }
        business = serializer.save()
        changed = {
            field: getattr(business, field)
            for field in serializer.validated_data
        }
        create_audit_log(
            actor=request.user,
            business=business,
            action="business.updated",
            target=business,
            previous=previous,
            new=changed,
            request=request,
        )
        return Response(BusinessSerializer(business).data)


class BusinessSubmitView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        business = submit_business(user=request.user, business=business, request=request)
        return Response(BusinessSerializer(business).data)


class BusinessPublishView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        business = set_publication(
            user=request.user,
            business=business,
            publish=True,
            request=request,
        )
        return Response(BusinessSerializer(business).data)


class BusinessUnpublishView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        business = set_publication(
            user=request.user,
            business=business,
            publish=False,
            request=request,
        )
        return Response(BusinessSerializer(business).data)


class BusinessReviewView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, business_id, action):
        action_permissions = {
            "approve": "platform.business.approve",
            "reject": "platform.business.reject",
            "suspend": "platform.business.suspend",
            "reinstate": "platform.business.reinstate",
        }
        required_permission = action_permissions.get(action)
        if not required_permission or not has_platform_permission(
            request.user, required_permission
        ):
            raise PermissionDenied("You do not have permission to perform this review action.")
        business = get_object_or_404(Business, pk=business_id)
        reason = request.data.get("reason", "")
        if not isinstance(reason, str):
            raise ValidationError({"reason": "Reason must be a string."})
        if action in {"reject", "suspend"} and not reason.strip():
            raise ValidationError({"reason": "A reason is required for this action."})
        business = transition_business(
            reviewer=request.user,
            business=business,
            target_status=action,
            reason=reason.strip(),
            request=request,
        )
        return Response(BusinessSerializer(business).data)


class BusinessRoleListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get_business(self, request, business_id, code):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, code):
            raise PermissionDenied("Not authorized.")
        return business

    def get(self, request, business_id):
        business = self.get_business(request, business_id, "role.view")
        roles = Role.objects.filter(business=business).prefetch_related("permissions")
        return Response(RoleSerializer(roles, many=True).data)

    @transaction.atomic
    def post(self, request, business_id):
        business = self.get_business(request, business_id, "role.create")
        serializer = RoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        name = serializer.validated_data["name"].strip()
        if Role.objects.filter(business=business, name__iexact=name).exists():
            raise ValidationError({"name": "Role already exists."})
        role = Role.objects.create(
            business=business,
            name=name,
            description=serializer.validated_data.get("description", ""),
            is_system=False,
        )
        create_audit_log(
            actor=request.user,
            business=business,
            action="role.created",
            target=role,
            new={"name": name},
            request=request,
        )
        return Response(RoleSerializer(role).data, status=status.HTTP_201_CREATED)


class BusinessPermissionCatalogView(APIView):
    """Expose only business-scoped permissions for the role editor."""
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "role.view"):
            raise PermissionDenied("Not authorized to view role permissions.")
        permissions = Permission.objects.filter(is_platform_permission=False).order_by(
            "code"
        )
        return Response(
            [
                {
                    "id": str(permission.id),
                    "code": permission.code,
                    "name": permission.name,
                    "description": permission.description,
                }
                for permission in permissions
            ]
        )


class BusinessRoleDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, business_id, role_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "role.update"):
            raise PermissionDenied("Not authorized.")
        role = get_object_or_404(Role, pk=role_id, business=business)
        if role.is_system:
            raise PermissionDenied("System roles cannot be changed.")
        serializer = RoleSerializer(role, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        previous = {"name": role.name, "description": role.description}
        role = serializer.save()
        create_audit_log(
            actor=request.user,
            business=business,
            action="role.updated",
            target=role,
            previous=previous,
            new={"name": role.name, "description": role.description},
            request=request,
        )
        return Response(RoleSerializer(role).data)

    def delete(self, request, business_id, role_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "role.delete"):
            raise PermissionDenied("Not authorized.")
        role = get_object_or_404(Role, pk=role_id, business=business)
        if role.is_system or role.memberships.exists():
            raise ValidationError({"detail": "System or assigned roles cannot be deleted."})
        create_audit_log(
            actor=request.user,
            business=business,
            action="role.deleted",
            target=role,
            previous={"name": role.name},
            request=request,
        )
        role.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class BusinessRolePermissionView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, business_id, role_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "role.update"):
            raise PermissionDenied("Not authorized.")
        role = get_object_or_404(Role, pk=role_id, business=business)
        if role.is_system:
            raise PermissionDenied("System role permissions cannot be changed.")

        codes = request.data.get("permission_codes")
        if not isinstance(codes, list) or any(
            not isinstance(code, str) for code in codes
        ):
            raise ValidationError({"permission_codes": "A list of permission codes is required."})
        if len(codes) != len(set(codes)):
            raise ValidationError({"permission_codes": "Duplicate permission codes are not allowed."})

        permissions = list(
            Permission.objects.filter(code__in=codes, is_platform_permission=False)
        )
        if {permission.code for permission in permissions} != set(codes):
            raise ValidationError(
                {"permission_codes": "Unknown or platform-only permission code supplied."}
            )

        previous_codes = sorted(role.permissions.values_list("code", flat=True))
        role.permissions.set(permissions)
        invalidate_business_role_permissions(role)
        create_audit_log(
            actor=request.user,
            business=business,
            action="role.permissions.updated",
            target=role,
            previous={"permission_codes": previous_codes},
            new={"permission_codes": sorted(codes)},
            request=request,
        )
        return Response(RoleSerializer(role).data)
