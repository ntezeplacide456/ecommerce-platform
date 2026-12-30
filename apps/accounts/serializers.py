from rest_framework import serializers

from .models import User


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "first_name",
            "last_name",
            "phone_number",
            "email_verified",
            "phone_verified",
            "date_joined",
        )
        read_only_fields = (
            "id",
            "email",
            "email_verified",
            "phone_verified",
            "date_joined",
        )
