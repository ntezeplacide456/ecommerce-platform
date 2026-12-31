from rest_framework import serializers

from .models import (
    Cart,
    CartItem,
    OfflinePaymentMethod,
    OfflinePaymentSubmission,
    Order,
    OrderItem,
)


class CartItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    unit_price = serializers.DecimalField(
        source="product.base_price",
        max_digits=14,
        decimal_places=2,
        read_only=True,
    )
    line_total = serializers.SerializerMethodField()

    def get_line_total(self, obj):
        return str(obj.product.base_price * obj.quantity)
    class Meta:
        model = CartItem
        fields = (
            "id",
            "product",
            "product_name",
            "unit_price",
            "quantity",
            "line_total",
            "updated_at",
        )
        read_only_fields = ("id", "product_name", "unit_price", "updated_at")


class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    subtotal = serializers.SerializerMethodField()
    business_name = serializers.CharField(source="business.name", read_only=True)
    business_slug = serializers.CharField(source="business.slug", read_only=True)
    class Meta:
        model = Cart
        fields = (
            "id",
            "business",
            "business_name",
            "business_slug",
            "currency",
            "status",
            "items",
            "subtotal",
            "created_at",
            "updated_at",
        )
    def get_subtotal(self, obj):
        return str(
            sum(
                (item.product.base_price * item.quantity for item in obj.items.all()),
                start=0,
            )
        )


class CartItemInputSerializer(serializers.Serializer):
    product_id = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1, max_value=999)


class ShippingAddressSerializer(serializers.Serializer):
    recipient_name = serializers.CharField(max_length=200)
    phone = serializers.CharField(max_length=32)
    address_line1 = serializers.CharField(max_length=240)
    city = serializers.CharField(max_length=100)
    district = serializers.CharField(max_length=100, required=False, allow_blank=True)
    province = serializers.CharField(max_length=100, required=False, allow_blank=True)
    country = serializers.CharField(max_length=100)
    delivery_notes = serializers.CharField(max_length=500, required=False, allow_blank=True)


class CheckoutInputSerializer(serializers.Serializer):
    customer_name = serializers.CharField(max_length=200)
    customer_email = serializers.EmailField()
    shipping_address = ShippingAddressSerializer()


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ("id", "product", "product_name", "sku", "quantity", "unit_price", "line_total")


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    business_name = serializers.CharField(source="business.name", read_only=True)
    business_slug = serializers.CharField(source="business.slug", read_only=True)
    payment_status = serializers.SerializerMethodField()

    def get_payment_status(self, obj):
        prefetched = getattr(obj, "_prefetched_objects_cache", {}).get("payment_submissions")
        if prefetched is not None:
            latest = prefetched[0] if prefetched else None
        else:
            latest = obj.payment_submissions.first()
        return latest.status if latest else "NOT_SUBMITTED"
    class Meta:
        model = Order
        fields = (
            "id",
            "number",
            "business",
            "business_name",
            "business_slug",
            "status",
            "currency",
            "subtotal",
            "shipping_total",
            "grand_total",
            "customer_name",
            "customer_email",
            "shipping_address",
            "items",
            "payment_status",
            "created_at",
        )
        read_only_fields = fields


class OfflinePaymentMethodSerializer(serializers.ModelSerializer):
    class Meta:
        model = OfflinePaymentMethod
        fields = (
            "id",
            "business",
            "product",
            "scope",
            "method_type",
            "recipient_name",
            "phone_number",
            "payment_code",
            "instructions",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "business", "created_at", "updated_at")

    def validate(self, attrs):
        product = attrs.get("product", getattr(self.instance, "product", None))
        scope = attrs.get("scope", getattr(self.instance, "scope", "BUSINESS"))
        business = self.context["business"]
        if scope == "BUSINESS" and product:
            raise serializers.ValidationError(
                {"product": "Business-level methods cannot target a product."}
            )
        if scope == "PRODUCT" and not product:
            raise serializers.ValidationError(
                {"product": "Select a product for a product-specific payment method."}
            )
        if product and product.business_id != business.id:
            raise serializers.ValidationError({"product": "Product must belong to this business."})
        method_type = attrs.get(
            "method_type",
            getattr(self.instance, "method_type", "MOBILE_MONEY"),
        )
        if method_type == "MOBILE_MONEY" and not attrs.get(
            "phone_number",
            getattr(self.instance, "phone_number", ""),
        ):
            raise serializers.ValidationError({"phone_number": "Phone number is required."})
        if method_type == "MOMO_PAY" and not attrs.get(
            "payment_code",
            getattr(self.instance, "payment_code", ""),
        ):
            raise serializers.ValidationError({"payment_code": "MoMo Pay code is required."})
        return attrs


class OfflinePaymentSubmissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = OfflinePaymentSubmission
        fields = (
            "id",
            "order",
            "payment_method",
            "amount",
            "payer_phone",
            "transaction_reference",
            "proof_url",
            "status",
            "review_note",
            "created_at",
        )
        read_only_fields = ("id", "order", "status", "review_note", "created_at")
