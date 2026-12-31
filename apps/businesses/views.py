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
from apps.authorization.services import has_business_permission, has_platform_permission, invalidate_business_permissions
from .models import Business
from .serializers import BusinessCreateSerializer, BusinessSerializer, RoleSerializer
from .services import register_business, set_publication, submit_business, transition_business


class BusinessListCreateView(GenericAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = BusinessCreateSerializer

    def get(self, request):
        qs = Business.objects.filter(memberships__user=request.user, memberships__status="ACTIVE").distinct().order_by("-created_at")
        return Response(BusinessSerializer(qs, many=True).data)

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        business = register_business(user=request.user, data=serializer.validated_data, request=request)
        return Response(BusinessSerializer(business).data, status=status.HTTP_201_CREATED)


class BusinessDetailView(APIView):
    permission_classes = [IsAuthenticated]
    def get_business(self, request, business_id, permission="business.view"):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, permission):
            raise PermissionDenied("You do not have permission to access this business.")
        return business
    def get(self, request, business_id):
        return Response(BusinessSerializer(self.get_business(request, business_id)).data)
    def patch(self, request, business_id):
        business = self.get_business(request, business_id, "business.update")
        serializer = BusinessCreateSerializer(business, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(BusinessSerializer(business).data)


class BusinessSubmitView(APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        submit_business(user=request.user, business=business, request=request)
        return Response(BusinessSerializer(business).data)


class BusinessPublishView(APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        set_publication(user=request.user, business=business, publish=True, request=request)
        return Response(BusinessSerializer(business).data)


class BusinessUnpublishView(APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        set_publication(user=request.user, business=business, publish=False, request=request)
        return Response(BusinessSerializer(business).data)


class BusinessReviewView(APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request, business_id, action):
        if not request.user.is_staff and not has_platform_permission(request.user, "platform.business.review"):
            raise PermissionDenied("Platform review permission required.")
        business = get_object_or_404(Business, pk=business_id)
        reason = request.data.get("reason", "")
        if action == "reject" and not reason.strip():
            raise ValidationError({"reason": "A rejection reason is required."})
        transition_business(reviewer=request.user, business=business, target_status=action, reason=reason, request=request)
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
        return Response(RoleSerializer(Role.objects.filter(business=business).prefetch_related("permissions"), many=True).data)
    @transaction.atomic
    def post(self, request, business_id):
        business = self.get_business(request, business_id, "role.create")
        serializer = RoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        name = serializer.validated_data["name"].strip()
        if Role.objects.filter(business=business, name__iexact=name).exists():
            raise ValidationError({"name": "Role already exists."})
        role = Role.objects.create(business=business, name=name, description=serializer.validated_data.get("description", ""), is_system=False)
        create_audit_log(actor=request.user, business=business, action="role.created", target=role, new={"name": name}, request=request)
        return Response(RoleSerializer(role).data, status=201)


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
        serializer.save()
        invalidate_business_permissions(request.user.id, business.id)
        return Response(RoleSerializer(role).data)
    def delete(self, request, business_id, role_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "role.delete"):
            raise PermissionDenied("Not authorized.")
        role = get_object_or_404(Role, pk=role_id, business=business)
        if role.is_system or role.memberships.exists():
            raise ValidationError({"detail": "System or assigned roles cannot be deleted."})
        role.delete()
        return Response(status=204)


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
        if not isinstance(codes, list) or any(not isinstance(code, str) for code in codes):
            raise ValidationError({"permission_codes": "A list of permission codes is required."})
        permissions = list(Permission.objects.filter(code__in=set(codes)))
        if {p.code for p in permissions} != set(codes):
            raise ValidationError({"permission_codes": "Unknown permission code supplied."})
        role.permissions.set(permissions)
        invalidate_business_permissions(request.user.id, business.id)
        return Response(RoleSerializer(role).data)
