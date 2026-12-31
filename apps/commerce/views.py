import uuid
from decimal import Decimal
from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.businesses.models import Business
from apps.products.models import Product
from apps.inventory.models import InventoryItem
from apps.authorization.services import has_business_permission
from .models import Cart, CartItem, Order, OrderItem
from .serializers import CartSerializer, CartItemInputSerializer, OrderSerializer


def _cart(customer, business):
    cart, _ = Cart.objects.get_or_create(business=business, customer=customer, status=Cart.Status.ACTIVE, defaults={"currency": "RWF"})
    return cart


class CartView(APIView):
    permission_classes = [IsAuthenticated]
    def get_business(self, business_id):
        return get_object_or_404(Business, pk=business_id, approval_status=Business.ApprovalStatus.APPROVED, publication_status=Business.PublicationStatus.PUBLISHED)
    def get(self, request, business_id):
        business = self.get_business(business_id)
        cart = _cart(request.user, business)
        return Response(CartSerializer(cart).data)
    def post(self, request, business_id):
        business = self.get_business(business_id)
        serializer = CartItemInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = get_object_or_404(Product, pk=serializer.validated_data["product_id"], business=business, publication_status=Product.PublicationStatus.PUBLISHED, visibility=Product.Visibility.PUBLIC)
        cart = _cart(request.user, business)
        item, created = CartItem.objects.update_or_create(cart=cart, product=product, defaults={"quantity": serializer.validated_data["quantity"]})
        return Response(CartSerializer(cart).data, status=201 if created else 200)
    def delete(self, request, business_id):
        business = self.get_business(business_id)
        cart = _cart(request.user, business)
        product_id = request.query_params.get("product_id")
        if product_id:
            CartItem.objects.filter(cart=cart, product_id=product_id).delete()
        else:
            cart.items.all().delete()
        return Response(CartSerializer(cart).data)


class CheckoutView(APIView):
    permission_classes = [IsAuthenticated]
    @transaction.atomic
    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id, approval_status=Business.ApprovalStatus.APPROVED, publication_status=Business.PublicationStatus.PUBLISHED)
        cart = get_object_or_404(Cart.objects.select_for_update(), business=business, customer=request.user, status=Cart.Status.ACTIVE)
        items = list(cart.items.select_related("product").order_by("product_id"))
        if not items:
            raise ValidationError({"cart": "Cannot checkout an empty cart."})
        name = str(request.data.get("customer_name") or "").strip()
        email = str(request.data.get("customer_email") or request.user.email).strip()
        address = request.data.get("shipping_address")
        if not name or not email or not isinstance(address, dict) or not address:
            raise ValidationError({"customer_name": "Name, email and a shipping_address object are required."})
        subtotal = Decimal("0.00")
        for item in items:
            product = Product.objects.select_for_update().get(pk=item.product_id, business=business)
            if product.publication_status != Product.PublicationStatus.PUBLISHED or product.visibility != Product.Visibility.PUBLIC:
                raise ValidationError({"cart": f"{product.name} is no longer available."})
            if product.currency != cart.currency:
                raise ValidationError({"cart": "Products in one order must use the same currency."})
            subtotal += product.base_price * item.quantity
            stock = InventoryItem.objects.select_for_update().filter(business=business, product=product, variant__isnull=True).first()
            if stock is not None:
                available = stock.quantity_on_hand - stock.quantity_reserved
                if available < item.quantity:
                    raise ValidationError({"stock": f"Insufficient stock for {product.name}."})
                stock.quantity_reserved = F("quantity_reserved") + item.quantity
                stock.save(update_fields=["quantity_reserved", "updated_at"])
        order = Order.objects.create(number=f"ORD-{timezone.now():%Y%m%d}-{uuid.uuid4().hex[:10].upper()}", business=business, customer=request.user, currency=cart.currency, subtotal=subtotal, shipping_total=Decimal("0.00"), grand_total=subtotal, customer_name=name, customer_email=email, shipping_address=address)
        for item in items:
            product = item.product
            OrderItem.objects.create(order=order, product=product, product_name=product.name, sku=product.sku, quantity=item.quantity, unit_price=product.base_price, line_total=product.base_price * item.quantity)
        cart.status = Cart.Status.CONVERTED
        cart.save(update_fields=["status", "updated_at"])
        return Response(OrderSerializer(order).data, status=201)


class CustomerOrderListView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        orders = Order.objects.filter(customer=request.user).prefetch_related("items").order_by("-created_at")
        return Response(OrderSerializer(orders, many=True).data)


class BusinessOrderListView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "order.view"):
            raise PermissionDenied("Not authorized to view business orders.")
        orders = Order.objects.filter(business=business).prefetch_related("items").order_by("-created_at")
        return Response(OrderSerializer(orders, many=True).data)
