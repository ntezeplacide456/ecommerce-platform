# # from rest_framework import serializers

# # from apps.authorization.models import Role

# # from .models import Business


# # class BusinessSerializer(serializers.ModelSerializer):
# #     class Meta:
# #         model = Business
# #         fields = (
# #             "id",
# #             "name",
# #             "slug",
# #             "description",
# #             "contact_email",
# #             "contact_phone",
# #             "country",
# #             "city",
# #             "address",
# #             "approval_status",
# #             "publication_status",
# #             "submitted_at",
# #             "reviewed_at",
# #             "rejection_reason",
# #             "created_at",
# #             "updated_at",
# #         )
# #         read_only_fields = (
# #             "id",
# #             "slug",
# #             "approval_status",
# #             "publication_status",
# #             "submitted_at",
# #             "reviewed_at",
# #             "rejection_reason",
# #             "created_at",
# #             "updated_at",
# #         )


# # class BusinessCreateSerializer(serializers.ModelSerializer):
# #     class Meta:
# #         model = Business
# #         fields = (
# #             "name",
# #             "description",
# #             "contact_email",
# #             "contact_phone",
# #             "country",
# #             "city",
# #             "address",
# #         )


# # class BusinessTransitionSerializer(serializers.Serializer):
# #     reason = serializers.CharField(max_length=1000, required=False, allow_blank=True)


# # class RoleSerializer(serializers.ModelSerializer):
# #     permission_codes = serializers.SerializerMethodField()

# #     class Meta:
# #         model = Role
# #         fields = (
# #             "id",
# #             "name",
# #             "description",
# #             "is_system",
# #             "permission_codes",
# #             "created_at",
# #             "updated_at",
# #         )
# #         read_only_fields = ("id", "is_system", "created_at", "updated_at")

# #     def get_permission_codes(self, obj):
# #         return list(obj.permissions.values_list("code", flat=True).order_by("code"))
# # from rest_framework import serializers

# # from apps.authorization.models import Role

# # from .models import Business


# # class BusinessSerializer(serializers.ModelSerializer):
# #     class Meta:
# #         model = Business
# #         fields = (
# #             "id",
# #             "name",
# #             "slug",
# #             "description",
# #             "contact_email",
# #             "contact_phone",
# #             "country",
# #             "city",
# #             "address",
# #             "approval_status",
# #             "publication_status",
# #             "submitted_at",
# #             "reviewed_at",
# #             "rejection_reason",
# #             "created_at",
# #             "updated_at",
# #         )
# #         read_only_fields = (
# #             "id",
# #             "slug",
# #             "approval_status",
# #             "publication_status",
# #             "submitted_at",
# #             "reviewed_at",
# #             "rejection_reason",
# #             "created_at",
# #             "updated_at",
# #         )


# # class BusinessCreateSerializer(serializers.ModelSerializer):
# #     class Meta:
# #         model = Business
# #         fields = (
# #             "name",
# #             "description",
# #             "contact_email",
# #             "contact_phone",
# #             "country",
# #             "city",
# #             "address",
# #         )
# #         extra_kwargs = {
# #             "name": {"help_text": "Business display name", "example": "Kigali Spice Restaurant"},
# #             "description": {"help_text": "Short description", "example": "Traditional Rwandan cuisine and modern café."},
# #             "contact_email": {"help_text": "Business contact email", "example": "kigalispice@example.rw"},
# #             "contact_phone": {"help_text": "Business phone number", "example": "+250788123456"},
# #             "country": {"help_text": "Country", "example": "Rwanda"},
# #             "city": {"help_text": "City", "example": "Kigali"},
# #             "address": {"help_text": "Street address", "example": "KG 11 Ave, Remera, Kigali"},
# #         }


# # class BusinessTransitionSerializer(serializers.Serializer):
# #     reason = serializers.CharField(max_length=1000, required=False, allow_blank=True)


# # class RoleSerializer(serializers.ModelSerializer):
# #     permission_codes = serializers.SerializerMethodField()

# #     class Meta:
# #         model = Role
# #         fields = (
# #             "id",
# #             "name",
# #             "description",
# #             "is_system",
# #             "permission_codes",
# #             "created_at",
# #             "updated_at",
# #         )
# #         read_only_fields = ("id", "is_system", "created_at", "updated_at")

# #     def get_permission_codes(self, obj):
# #         return list(obj.permissions.values_list("code", flat=True).order_by("code"))

    
# from drf_spectacular.utils import extend_schema_field
# from rest_framework import serializers

# from apps.authorization.models import Role

# from .models import Business


# class BusinessSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = Business
#         fields = (
#             "id",
#             "name",
#             "slug",
#             "description",
#             "contact_email",
#             "contact_phone",
#             "country",
#             "city",
#             "address",
#             "approval_status",
#             "publication_status",
#             "submitted_at",
#             "reviewed_at",
#             "rejection_reason",
#             "created_at",
#             "updated_at",
#         )
#         read_only_fields = (
#             "id",
#             "slug",
#             "approval_status",
#             "publication_status",
#             "submitted_at",
#             "reviewed_at",
#             "rejection_reason",
#             "created_at",
#             "updated_at",
#         )



# class BusinessCreateSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = Business
#         fields = (
#             "name",
#             "description",
#             "contact_email",
#             "contact_phone",
#             "country",
#             "city",
#             "address",
#         )
#         extra_kwargs = {
#             "name": {"help_text": "Business display name"},
#             "description": {"help_text": "Short description"},
#             "contact_email": {"help_text": "Business contact email"},
#             "contact_phone": {"help_text": "Business phone number"},
#             "country": {"help_text": "Country"},
#             "city": {"help_text": "City"},
#             "address": {"help_text": "Street address"},
#         }

# class BusinessTransitionSerializer(serializers.Serializer):
#     reason = serializers.CharField(max_length=1000, required=False, allow_blank=True)


# class RoleSerializer(serializers.ModelSerializer):
#     permission_codes = serializers.SerializerMethodField()

#     class Meta:
#         model = Role
#         fields = (
#             "id",
#             "name",
#             "description",
#             "is_system",
#             "permission_codes",
#             "created_at",
#             "updated_at",
#         )
#         read_only_fields = ("id", "is_system", "created_at", "updated_at")

#     @extend_schema_field(serializers.ListField(child=serializers.CharField()))
#     def get_permission_codes(self, obj) -> list[str]:
#         return list(obj.permissions.values_list("code", flat=True).order_by("code"))
from drf_spectacular.utils import (
    OpenApiExample,
    extend_schema_field,
    extend_schema_serializer,
)
from rest_framework import serializers

from apps.authorization.models import Role

from .models import Business


class BusinessSerializer(serializers.ModelSerializer):
    class Meta:
        model = Business
        fields = (
            "id",
            "name",
            "slug",
            "description",
            "contact_email",
            "contact_phone",
            "country",
            "city",
            "address",
            "approval_status",
            "publication_status",
            "submitted_at",
            "reviewed_at",
            "rejection_reason",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "slug",
            "approval_status",
            "publication_status",
            "submitted_at",
            "reviewed_at",
            "rejection_reason",
            "created_at",
            "updated_at",
        )


@extend_schema_serializer(
    examples=[
        OpenApiExample(
            "Create Business Example",
            value={
                "name": "Kigali Spice Restaurant",
                "description": "Traditional Rwandan cuisine and modern cafe.",
                "contact_email": "kigalispice@example.rw",
                "contact_phone": "+250788123456",
                "country": "Rwanda",
                "city": "Kigali",
                "address": "KG 11 Ave, Remera, Kigali",
            },
            request_only=True,
        )
    ]
)
class BusinessCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Business
        fields = (
            "name",
            "description",
            "contact_email",
            "contact_phone",
            "country",
            "city",
            "address",
        )
        extra_kwargs = {
            "name": {"required": True, "help_text": "Business display name"},
            "description": {
                "required": False,
                "allow_blank": True,
                "help_text": "Short description",
            },
            "contact_email": {
                "required": False,
                "allow_blank": True,
                "help_text": "Business contact email",
            },
            "contact_phone": {
                "required": False,
                "allow_blank": True,
                "help_text": "Business phone number",
            },
            "country": {"required": True, "help_text": "Country"},
            "city": {"required": True, "help_text": "City"},
            "address": {
                "required": False,
                "allow_blank": True,
                "help_text": "Street address",
            },
        }


class BusinessTransitionSerializer(serializers.Serializer):
    reason = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True,
        help_text="Optional reason for submitting, approving, rejecting, or changing status",
    )


class RoleSerializer(serializers.ModelSerializer):
    permission_codes = serializers.SerializerMethodField()

    class Meta:
        model = Role
        fields = (
            "id",
            "name",
            "description",
            "is_system",
            "permission_codes",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "is_system", "created_at", "updated_at")

    @extend_schema_field(serializers.ListField(child=serializers.CharField()))
    def get_permission_codes(self, obj) -> list[str]:
        return list(obj.permissions.values_list("code", flat=True).order_by("code"))