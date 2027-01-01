from decimal import Decimal

from rest_framework import serializers

from .models import ProductVariant


class VariantSerializer(serializers.ModelSerializer):
    selected_attribute_value_ids = serializers.SerializerMethodField()

    def get_selected_attribute_value_ids(self, obj):
        return list(obj.attribute_values.values_list("attribute_value_id", flat=True))

    name = serializers.CharField(max_length=200, allow_blank=False, required=True)
    attribute_value_ids = serializers.ListField(
        child=serializers.UUIDField(), write_only=True, required=False,
    )

    class Meta:
        model = ProductVariant
        fields = (
            "id", "name", "sku", "barcode", "price_adjustment", "explicit_price", "weight",
            "dimensions", "is_active", "attribute_value_ids", "selected_attribute_value_ids", "created_at", "updated_at",
        )
        read_only_fields = ("id", "sku", "selected_attribute_value_ids", "created_at", "updated_at")

    def validate_explicit_price(self, value):
        if value is not None and value < Decimal("0"):
            raise serializers.ValidationError("Explicit price cannot be negative.")
        return value

    def validate_attribute_value_ids(self, value):
        if len(set(value)) != len(value):
            raise serializers.ValidationError("Duplicate attribute values are not allowed.")
        return value
