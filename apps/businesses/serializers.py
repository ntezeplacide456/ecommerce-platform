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
            "description": {"required": False},
            "contact_phone": {"required": False},
            "address": {"required": False},
        }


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
        read_only_fields = (
            "id",
            "is_system",
            "permission_codes",
            "created_at",
            "updated_at",
        )

    def get_permission_codes(self, obj):
        return list(
            obj.permissions.filter(is_platform_permission=False)
            .order_by("code")
            .values_list("code", flat=True)
        )
