from rest_framework import serializers
from .models import Cart, CartItem, Order, OrderItem


class CartItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    unit_price = serializers.DecimalField(source="product.base_price", max_digits=14, decimal_places=2, read_only=True)
    class Meta:
        model = CartItem
        fields = ("id", "product", "product_name", "unit_price", "quantity", "updated_at")
        read_only_fields = ("id", "product_name", "unit_price", "updated_at")


class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    subtotal = serializers.SerializerMethodField()
    class Meta:
        model = Cart
        fields = ("id", "business", "currency", "status", "items", "subtotal", "created_at", "updated_at")
    def get_subtotal(self, obj):
        return str(sum((item.product.base_price * item.quantity for item in obj.items.all()), start=0))


class CartItemInputSerializer(serializers.Serializer):
    product_id = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1, max_value=999)


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ("id", "product", "product_name", "sku", "quantity", "unit_price", "line_total")


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    class Meta:
        model = Order
        fields = ("id", "number", "business", "status", "currency", "subtotal", "shipping_total", "grand_total", "customer_name", "customer_email", "shipping_address", "items", "created_at")
        read_only_fields = fields
