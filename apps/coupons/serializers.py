from rest_framework import serializers

from .models import Coupon


class CouponSerializer(serializers.ModelSerializer):
    code = serializers.CharField(max_length=64)

    class Meta:
        model = Coupon
        fields = (
            "id",
            "code",
            "promotion",
            "starts_at",
            "ends_at",
            "usage_limit",
            "usage_limit_per_customer",
            "minimum_subtotal",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def validate_code(self, value):
        normalized = value.strip().upper()
        if len(normalized) < 3:
            raise serializers.ValidationError("Coupon code is too short.")
        return normalized

    def validate_promotion(self, value):
        if self.context.get("business") and value.business_id != self.context["business"].id:
            raise serializers.ValidationError("Coupon promotion must belong to this business.")
        return value

    def validate(self, attrs):
        starts = attrs.get("starts_at", getattr(self.instance, "starts_at", None))
        ends = attrs.get("ends_at", getattr(self.instance, "ends_at", None))
        if starts is not None and ends is not None and starts >= ends:
            raise serializers.ValidationError({"ends_at": "ends_at must be after starts_at."})
        return attrs
