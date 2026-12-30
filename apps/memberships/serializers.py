from rest_framework import serializers

from apps.authorization.models import Role

from .models import BusinessInvitation, BusinessMembership


class InvitationSerializer(serializers.ModelSerializer):
    role_id = serializers.UUIDField(write_only=True)

    class Meta:
        model = BusinessInvitation
        fields = ("id", "email", "role_id", "status", "expires_at", "created_at")
        read_only_fields = ("id", "status", "expires_at", "created_at")

    def validate_role_id(self, value):
        request = self.context["request"]
        business = self.context["business"]
        role = Role.objects.filter(pk=value, business=business).first()
        if not role:
            raise serializers.ValidationError("Role must belong to this business.")
        if not request.user.is_authenticated:
            raise serializers.ValidationError("Authentication required.")
        return role


class MemberSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    name = serializers.SerializerMethodField()
    role_id = serializers.UUIDField(write_only=True, required=False)
    status_value = serializers.CharField(source="status", read_only=True)

    class Meta:
        model = BusinessMembership
        fields = (
            "id",
            "email",
            "name",
            "role_id",
            "role",
            "status_value",
            "joined_at",
            "created_at",
        )
        read_only_fields = ("id", "role", "joined_at", "created_at")

    def get_name(self, obj):
        return f"{obj.user.first_name} {obj.user.last_name}".strip()
