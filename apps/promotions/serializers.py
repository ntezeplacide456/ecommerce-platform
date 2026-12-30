from rest_framework import serializers

from .models import Promotion


class PromotionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Promotion
        fields = (
            "id",
            "name",
            "description",
            "promotion_type",
            "discount_type",
            "discount_value",
            "maximum_discount",
            "minimum_subtotal",
            "starts_at",
            "ends_at",
            "status",
            "priority",
            "stacking_policy",
            "is_stackable",
            "usage_limit",
            "usage_limit_per_customer",
            "quantity_minimum",
            "quantity_step",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "status", "created_at", "updated_at")

    def validate(self, attrs):
        if attrs.get("starts_at", getattr(self.instance, "starts_at", None)) >= attrs.get(
            "ends_at",
            getattr(self.instance, "ends_at", None),
        ):
            raise serializers.ValidationError({"ends_at": "ends_at must be after starts_at."})
        if (
            attrs.get("discount_type", getattr(self.instance, "discount_type", None))
            == Promotion.DiscountType.PERCENTAGE
        ):
            value = attrs.get("discount_value", getattr(self.instance, "discount_value", None))
            if value is None or value < 0 or value > 100:
                raise serializers.ValidationError(
                    {"discount_value": "Percentage must be between 0 and 100."}
                )
        return attrs
