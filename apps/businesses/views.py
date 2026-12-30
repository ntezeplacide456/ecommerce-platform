# from django.db import transaction
# from django.shortcuts import get_object_or_404
# from drf_spectacular.utils import extend_schema
# from rest_framework import status
# from rest_framework.exceptions import PermissionDenied, ValidationError
# from rest_framework.generics import CreateAPIView
# from rest_framework.permissions import IsAuthenticated
# from rest_framework.response import Response
# from rest_framework.views import APIView

# from apps.audit_logs.services import create_audit_log
# from apps.authorization.models import Permission, Role
# from apps.authorization.services import has_business_permission, invalidate_business_permissions
# from apps.memberships.models import BusinessMembership

# from .models import Business
# from .serializers import (
#     BusinessCreateSerializer,
#     BusinessSerializer,
#     RoleSerializer,
# )
# from .services import register_business, set_publication, submit_business


# class BusinessListCreateView(CreateAPIView):
#     permission_classes = [IsAuthenticated]
#     serializer_class = BusinessCreateSerializer

#     @extend_schema(
#         summary="List active businesses for current user",
#         responses={200: BusinessSerializer(many=True)},
#     )
#     def get(self, request, *args, **kwargs):
#         businesses = (
#             Business.objects.filter(
#                 memberships__user=request.user,
#                 memberships__status=BusinessMembership.Status.ACTIVE,
#             )
#             .distinct()
#             .order_by("-created_at")
#         )
#         return Response(BusinessSerializer(businesses, many=True).data)

#     @extend_schema(
#         summary="Create a new business",
#         request=BusinessCreateSerializer,
#         responses={201: BusinessSerializer},
#     )
#     def create(self, request, *args, **kwargs):
#         serializer = self.get_serializer(data=request.data)
#         serializer.is_valid(raise_exception=True)
#         business = register_business(
#             user=request.user, data=serializer.validated_data, request=request
#         )
#         return Response(BusinessSerializer(business).data, status=status.HTTP_201_CREATED)


# class BusinessSubmitView(APIView):
#     permission_classes = [IsAuthenticated]

#     @extend_schema(request=None, responses={200: BusinessSerializer})
#     def post(self, request, business_id):
#         business = get_object_or_404(Business, pk=business_id)
#         if not has_business_permission(request.user, business, "business.update"):
#             raise PermissionDenied("Not authorized to submit this business.")
#         submit_business(user=request.user, business=business, request=request)
#         return Response(BusinessSerializer(business).data)


# class BusinessPublishView(APIView):
#     permission_classes = [IsAuthenticated]

#     @extend_schema(request=None, responses={200: BusinessSerializer})
#     def post(self, request, business_id):
#         business = get_object_or_404(Business, pk=business_id)
#         set_publication(user=request.user, business=business, publish=True, request=request)
#         return Response(BusinessSerializer(business).data)


# class BusinessUnpublishView(APIView):
#     permission_classes = [IsAuthenticated]

#     @extend_schema(request=None, responses={200: BusinessSerializer})
#     def post(self, request, business_id):
#         business = get_object_or_404(Business, pk=business_id)
#         set_publication(user=request.user, business=business, publish=False, request=request)
#         return Response(BusinessSerializer(business).data)


# class BusinessRoleListCreateView(APIView):
#     permission_classes = [IsAuthenticated]

#     @extend_schema(responses={200: RoleSerializer(many=True)})
#     def get(self, request, business_id):
#         business = get_object_or_404(Business, pk=business_id)
#         if not has_business_permission(request.user, business, "role.view"):
#             raise PermissionDenied("Not authorized to view roles.")
#         roles = Role.objects.filter(business=business).prefetch_related("permissions")
#         return Response(RoleSerializer(roles, many=True).data)

#     @extend_schema(request=RoleSerializer, responses={201: RoleSerializer})
#     @transaction.atomic
#     def post(self, request, business_id):
#         business = get_object_or_404(Business, pk=business_id)
#         if not has_business_permission(request.user, business, "role.create"):
#             raise PermissionDenied("Not authorized to create roles.")
#         serializer = RoleSerializer(data=request.data)
#         serializer.is_valid(raise_exception=True)
#         name = serializer.validated_data["name"]
#         if Role.objects.filter(business=business, name__iexact=name).exists():
#             raise ValidationError({"name": "A role with this name already exists."})
#         role = Role.objects.create(
#             business=business,
#             name=name,
#             description=serializer.validated_data.get("description", ""),
#             is_system=False,
#         )
#         create_audit_log(
#             actor=request.user,
#             business=business,
#             action="role.created",
#             target=role,
#             new={"name": role.name},
#             request=request,
#         )
#         return Response(RoleSerializer(role).data, status=status.HTTP_201_CREATED)


# class BusinessRoleDetailView(APIView):
#     permission_classes = [IsAuthenticated]

#     @extend_schema(request=RoleSerializer, responses={200: RoleSerializer})
#     @transaction.atomic
#     def patch(self, request, business_id, role_id):
#         business = get_object_or_404(Business, pk=business_id)
#         role = get_object_or_404(Role, pk=role_id, business=business)
#         if role.is_system:
#             raise PermissionDenied("System roles cannot be modified.")
#         if not has_business_permission(request.user, business, "role.update"):
#             raise PermissionDenied("Not authorized to update roles.")
#         serializer = RoleSerializer(role, data=request.data, partial=True)
#         serializer.is_valid(raise_exception=True)
#         previous = {"name": role.name, "description": role.description}
#         serializer.save()
#         invalidate_business_permissions(request.user.id, business.id)
#         create_audit_log(
#             actor=request.user,
#             business=business,
#             action="role.updated",
#             target=role,
#             previous=previous,
#             new={"name": role.name, "description": role.description},
#             request=request,
#         )
#         return Response(RoleSerializer(role).data)

#     @extend_schema(request=None, responses={204: None})
#     @transaction.atomic
#     def delete(self, request, business_id, role_id):
#         business = get_object_or_404(Business, pk=business_id)
#         role = get_object_or_404(Role, pk=role_id, business=business)
#         if role.is_system:
#             raise PermissionDenied("System roles cannot be deleted.")
#         if role.memberships.exists():
#             raise PermissionDenied("Roles assigned to members cannot be deleted.")
#         if not has_business_permission(request.user, business, "role.delete"):
#             raise PermissionDenied("Not authorized to delete roles.")
#         create_audit_log(
#             actor=request.user,
#             business=business,
#             action="role.deleted",
#             target=role,
#             previous={"name": role.name},
#             request=request,
#         )
#         role.delete()
#         return Response(status=status.HTTP_204_NO_CONTENT)


# class BusinessRolePermissionView(APIView):
#     permission_classes = [IsAuthenticated]

#     @extend_schema(
#         request={"application/json": {"type": "object", "properties": {
#             "permission_codes": {"type": "array", "items": {"type": "string"}}
#         }}},
#         responses={200: RoleSerializer},
#     )
#     @transaction.atomic
#     def post(self, request, business_id, role_id):
#         business = get_object_or_404(Business, pk=business_id)
#         role = get_object_or_404(Role, pk=role_id, business=business)
#         if role.is_system:
#             raise PermissionDenied("System role permissions cannot be changed.")
#         if not has_business_permission(request.user, business, "role.update"):
#             raise PermissionDenied("Not authorized to change role permissions.")
#         codes = request.data.get("permission_codes", [])
#         if not isinstance(codes, list):
#             raise PermissionDenied("permission_codes must be a list.")
#         permissions = Permission.objects.filter(code__in=codes)
#         invalid = set(codes) - set(permissions.values_list("code", flat=True))
#         if invalid:
#             raise ValidationError({"permission_codes": "Unknown permission code."})
#         unauthorized = []
#         for permission in permissions:
#             if permission.is_platform_permission:
#                 unauthorized.append(permission.code)
#             elif not has_business_permission(request.user, business, permission.code):
#                 unauthorized.append(permission.code)
#         if unauthorized:
#             raise PermissionDenied("Cannot delegate permissions you do not hold.")
#         role.permissions.add(*permissions)
#         invalidate_business_permissions(request.user.id, business.id)
#         create_audit_log(
#             actor=request.user,
#             business=business,
#             action="role.permissions.assigned",
#             target=role,
#             new={"permission_codes": sorted(codes)},
#             request=request,
#         )
#         return Response(RoleSerializer(role).data)

#     @extend_schema(
#         request={"application/json": {"type": "object", "properties": {
#             "permission_codes": {"type": "array", "items": {"type": "string"}}
#         }}},
#         responses={200: RoleSerializer},
#     )
#     @transaction.atomic
#     def delete(self, request, business_id, role_id):
#         business = get_object_or_404(Business, pk=business_id)
#         role = get_object_or_404(Role, pk=role_id, business=business)
#         if role.is_system:
#             raise PermissionDenied("System role permissions cannot be changed.")
#         if not has_business_permission(request.user, business, "role.update"):
#             raise PermissionDenied("Not authorized to change role permissions.")
#         codes = request.data.get("permission_codes", [])
#         if not isinstance(codes, list):
#             raise PermissionDenied("permission_codes must be a list.")
#         permissions = Permission.objects.filter(code__in=codes, is_platform_permission=False)
#         role.permissions.remove(*permissions)
#         invalidate_business_permissions(request.user.id, business.id)
#         create_audit_log(
#             actor=request.user,
#             business=business,
#             action="role.permissions.removed",
#             target=role,
#             previous={"permission_codes": sorted(codes)},
#             request=request,
#         )
#         return Response(RoleSerializer(role).data)
from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiExample, extend_schema
from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import CreateAPIView
from rest_framework.parsers import JSONParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit_logs.services import create_audit_log
from apps.authorization.models import Permission, Role
from apps.authorization.services import has_business_permission, invalidate_business_permissions
from apps.memberships.models import BusinessMembership

from .models import Business
from .serializers import (
    BusinessCreateSerializer,
    BusinessSerializer,
    BusinessTransitionSerializer,
    RoleSerializer,
)
from .services import register_business, set_publication, submit_business

BUSINESS_CREATE_EXAMPLES = [
    OpenApiExample(
        "Restaurant in Kigali",
        value={
            "name": "Kigali Spice Restaurant",
            "description": "Traditional Rwandan cuisine and modern café in Kigali.",
            "contact_email": "kigalispice@example.rw",
            "contact_phone": "+250788123456",
            "country": "Rwanda",
            "city": "Kigali",
            "address": "KG 11 Ave, Remera, Kigali",
        },
        request_only=True,
    ),
    OpenApiExample(
        "Retail shop in Kigali",
        value={
            "name": "Nteziryayo Fashion House",
            "description": "Made-in-Rwanda clothing, shoes, and accessories.",
            "contact_email": "shop@nteziryayo.rw",
            "contact_phone": "+250788654321",
            "country": "Rwanda",
            "city": "Kigali",
            "address": "KN 4 Ave, Nyarugenge, Kigali",
        },
        request_only=True,
    ),
]

ROLE_CREATE_EXAMPLES = [
    OpenApiExample(
        "Catalog Manager Role",
        value={
            "name": "Catalog Manager",
            "description": "Can manage categories and products",
        },
        request_only=True,
    ),
]

PERMISSION_CODES_REQUEST = {
    "application/json": {
        "type": "object",
        "properties": {
            "permission_codes": {
                "type": "array",
                "items": {"type": "string"},
                "example": ["product.view", "product.create", "inventory.view"],
            }
        },
        "required": ["permission_codes"],
    }
}


def _invalidate_role_members_permissions(business: Business, role: Role, actor_id=None) -> None:
    user_ids = set(
        BusinessMembership.objects.filter(
            business=business,
            role=role,
            status=BusinessMembership.Status.ACTIVE,
        ).values_list("user_id", flat=True)
    )
    if actor_id is not None:
        user_ids.add(actor_id)
    for user_id in user_ids:
        invalidate_business_permissions(user_id, business.id)


class BusinessListCreateView(CreateAPIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]
    serializer_class = BusinessCreateSerializer

    @extend_schema(
        operation_id="v1_businesses_list",
        summary="List active businesses for current user",
        responses={200: BusinessSerializer(many=True)},
    )
    def get(self, request, *args, **kwargs):
        businesses = (
            Business.objects.filter(
                memberships__user=request.user,
                memberships__status=BusinessMembership.Status.ACTIVE,
            )
            .distinct()
            .order_by("-created_at")
        )
        return Response(BusinessSerializer(businesses, many=True).data)

    @extend_schema(
        operation_id="v1_businesses_create",
        summary="Create a new business (any authenticated verified user)",
        request={"application/json": BusinessCreateSerializer},
        responses={201: BusinessSerializer},
        examples=BUSINESS_CREATE_EXAMPLES,
    )
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        business = register_business(
            user=request.user, data=serializer.validated_data, request=request
        )
        return Response(BusinessSerializer(business).data, status=status.HTTP_201_CREATED)


class BusinessSubmitView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]
    serializer_class = BusinessTransitionSerializer

    @extend_schema(
        operation_id="v1_businesses_submit",
        summary="Submit business for platform review",
        request={"application/json": BusinessTransitionSerializer},
        responses={200: BusinessSerializer},
    )
    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "business.update"):
            raise PermissionDenied("Not authorized to submit this business.")
        submit_business(user=request.user, business=business, request=request)
        return Response(BusinessSerializer(business).data)


class BusinessPublishView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]
    serializer_class = BusinessTransitionSerializer

    @extend_schema(
        operation_id="v1_businesses_publish",
        summary="Publish an approved business",
        request={"application/json": BusinessTransitionSerializer},
        responses={200: BusinessSerializer},
    )
    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        set_publication(user=request.user, business=business, publish=True, request=request)
        return Response(BusinessSerializer(business).data)


class BusinessUnpublishView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]
    serializer_class = BusinessTransitionSerializer

    @extend_schema(
        operation_id="v1_businesses_unpublish",
        summary="Unpublish a business",
        request={"application/json": BusinessTransitionSerializer},
        responses={200: BusinessSerializer},
    )
    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        set_publication(user=request.user, business=business, publish=False, request=request)
        return Response(BusinessSerializer(business).data)


class BusinessRoleListCreateView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]
    serializer_class = RoleSerializer

    @extend_schema(
        operation_id="v1_businesses_roles_list",
        summary="List roles for a business",
        responses={200: RoleSerializer(many=True)},
    )
    def get(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "role.view"):
            raise PermissionDenied("Not authorized to view roles.")
        roles = Role.objects.filter(business=business).prefetch_related("permissions")
        return Response(RoleSerializer(roles, many=True).data)

    @extend_schema(
        operation_id="v1_businesses_roles_create",
        request={"application/json": RoleSerializer},
        responses={201: RoleSerializer},
        examples=ROLE_CREATE_EXAMPLES,
    )
    @transaction.atomic
    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "role.create"):
            raise PermissionDenied("Not authorized to create roles.")
        serializer = RoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        name = serializer.validated_data["name"]
        if Role.objects.filter(business=business, name__iexact=name).exists():
            raise ValidationError({"name": "A role with this name already exists."})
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
            new={"name": role.name},
            request=request,
        )
        return Response(RoleSerializer(role).data, status=status.HTTP_201_CREATED)


class BusinessRoleDetailView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]
    serializer_class = RoleSerializer

    @extend_schema(
        operation_id="v1_businesses_roles_partial_update",
        summary="Update a role",
        request={"application/json": RoleSerializer},
        responses={200: RoleSerializer},
    )
    @transaction.atomic
    def patch(self, request, business_id, role_id):
        business = get_object_or_404(Business, pk=business_id)
        role = get_object_or_404(Role, pk=role_id, business=business)
        if role.is_system:
            raise PermissionDenied("System roles cannot be modified.")
        if not has_business_permission(request.user, business, "role.update"):
            raise PermissionDenied("Not authorized to update roles.")
        serializer = RoleSerializer(role, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        previous = {"name": role.name, "description": role.description}
        serializer.save()
        _invalidate_role_members_permissions(business, role, actor_id=request.user.id)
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

    @extend_schema(
        operation_id="v1_businesses_roles_destroy",
        summary="Delete a role",
        request=None,
        responses={204: None},
    )
    @transaction.atomic
    def delete(self, request, business_id, role_id):
        business = get_object_or_404(Business, pk=business_id)
        role = get_object_or_404(Role, pk=role_id, business=business)
        if role.is_system:
            raise PermissionDenied("System roles cannot be deleted.")
        if role.memberships.exists():
            raise PermissionDenied("Roles assigned to members cannot be deleted.")
        if not has_business_permission(request.user, business, "role.delete"):
            raise PermissionDenied("Not authorized to delete roles.")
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
    parser_classes = [JSONParser]
    serializer_class = RoleSerializer

    @extend_schema(
        operation_id="v1_businesses_roles_permissions_assign",
        summary="Assign permissions to a role",
        request=PERMISSION_CODES_REQUEST,
        responses={200: RoleSerializer},
    )
    @transaction.atomic
    def post(self, request, business_id, role_id):
        business = get_object_or_404(Business, pk=business_id)
        role = get_object_or_404(Role, pk=role_id, business=business)
        if role.is_system:
            raise PermissionDenied("System role permissions cannot be changed.")
        if not has_business_permission(request.user, business, "role.update"):
            raise PermissionDenied("Not authorized to change role permissions.")
        codes = request.data.get("permission_codes", [])
        if not isinstance(codes, list):
            raise PermissionDenied("permission_codes must be a list.")
        permissions = Permission.objects.filter(code__in=codes)
        invalid = set(codes) - set(permissions.values_list("code", flat=True))
        if invalid:
            raise ValidationError({"permission_codes": "Unknown permission code."})
        unauthorized = []
        for permission in permissions:
            if permission.is_platform_permission:
                unauthorized.append(permission.code)
            elif not has_business_permission(request.user, business, permission.code):
                unauthorized.append(permission.code)
        if unauthorized:
            raise PermissionDenied("Cannot delegate permissions you do not hold.")
        role.permissions.add(*permissions)
        _invalidate_role_members_permissions(business, role, actor_id=request.user.id)
        create_audit_log(
            actor=request.user,
            business=business,
            action="role.permissions.assigned",
            target=role,
            new={"permission_codes": sorted(codes)},
            request=request,
        )
        return Response(RoleSerializer(role).data)

    @extend_schema(
        operation_id="v1_businesses_roles_permissions_remove",
        summary="Remove permissions from a role",
        request=PERMISSION_CODES_REQUEST,
        responses={200: RoleSerializer},
    )
    @transaction.atomic
    def delete(self, request, business_id, role_id):
        business = get_object_or_404(Business, pk=business_id)
        role = get_object_or_404(Role, pk=role_id, business=business)
        if role.is_system:
            raise PermissionDenied("System role permissions cannot be changed.")
        if not has_business_permission(request.user, business, "role.update"):
            raise PermissionDenied("Not authorized to change role permissions.")
        codes = request.data.get("permission_codes", [])
        if not isinstance(codes, list):
            raise PermissionDenied("permission_codes must be a list.")
        permissions = Permission.objects.filter(code__in=codes, is_platform_permission=False)
        role.permissions.remove(*permissions)
        _invalidate_role_members_permissions(business, role, actor_id=request.user.id)
        create_audit_log(
            actor=request.user,
            business=business,
            action="role.permissions.removed",
            target=role,
            previous={"permission_codes": sorted(codes)},
            request=request,
        )
        return Response(RoleSerializer(role).data)