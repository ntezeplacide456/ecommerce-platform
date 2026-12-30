from rest_framework import serializers

from .models import Attribute, AttributeValue


class AttributeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attribute
        fields = (
            "id",
            "name",
            "slug",
            "data_type",
            "is_variant_attribute",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "slug", "created_at", "updated_at")


class AttributeValueSerializer(serializers.ModelSerializer):
    class Meta:
        model = AttributeValue
        fields = ("id", "value", "display_label", "sort_order", "metadata", "created_at")
        read_only_fields = ("id", "created_at")
