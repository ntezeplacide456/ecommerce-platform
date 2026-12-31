# from rest_framework.permissions import IsAuthenticated
# from rest_framework.response import Response
# from rest_framework.views import APIView

# from apps.memberships.models import BusinessMembership

# from .serializers import ProfileSerializer


# class ProfileView(APIView):
#     permission_classes = [IsAuthenticated]

#     def get(self, request):
#         return Response(ProfileSerializer(request.user).data)

#     def patch(self, request):
#         serializer = ProfileSerializer(request.user, data=request.data, partial=True)
#         serializer.is_valid(raise_exception=True)
#         serializer.save()
#         return Response(serializer.data)


# class AccountBusinessesView(APIView):
#     permission_classes = [IsAuthenticated]

#     def get(self, request):
#         memberships = (
#             BusinessMembership.objects.filter(user=request.user)
#             .exclude(status=BusinessMembership.Status.REMOVED)
#             .select_related("business", "role")
#             .order_by("-created_at")
#         )
#         return Response(
#             [
#                 {
#                     "id": str(item.business_id),
#                     "name": item.business.name,
#                     "slug": item.business.slug,
#                     "membership_status": item.status,
#                     "role": item.role.name,
#                 }
#                 for item in memberships
#             ]
#         )
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.memberships.models import BusinessMembership

from .serializers import ProfileSerializer

AccountBusinessItemSerializer = inline_serializer(
    name="AccountBusiness",
    fields={
        "id": serializers.UUIDField(),
        "name": serializers.CharField(),
        "slug": serializers.SlugField(),
        "membership_status": serializers.CharField(),
        "role": serializers.CharField(allow_null=True),
    },
)

AccountBusinessListSerializer = serializers.ListSerializer(child=AccountBusinessItemSerializer)


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ProfileSerializer

    @extend_schema(
        operation_id="v1_accounts_profile_retrieve",
        summary="Get current user profile",
        responses={200: ProfileSerializer},
    )
    def get(self, request):
        return Response(ProfileSerializer(request.user).data)

    @extend_schema(
        operation_id="v1_accounts_profile_partial_update",
        summary="Update current user profile",
        request=ProfileSerializer,
        responses={200: ProfileSerializer},
    )
    def patch(self, request):
        serializer = ProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class AccountBusinessesView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = AccountBusinessListSerializer

    @extend_schema(
        operation_id="v1_accounts_businesses_list",
        summary="List business memberships for current user",
        responses={200: AccountBusinessListSerializer},
    )
    def get(self, request):
        memberships = (
            BusinessMembership.objects.filter(user=request.user)
            .exclude(status=BusinessMembership.Status.REMOVED)
            .select_related("business", "role")
            .order_by("-created_at")
        )
        data = [
            {
                "id": str(item.business_id),
                "name": item.business.name,
                "slug": item.business.slug,
                "membership_status": item.status,
                "role": item.role.name if item.role else None,
            }
            for item in memberships
        ]
        return Response(data)

from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def customer_profile_page(request):
    return render(request, "accounts/profile.html")
