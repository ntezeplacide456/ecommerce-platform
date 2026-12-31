import uuid
from decimal import Decimal

from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache
from django.utils import timezone
from rest_framework.exceptions import ValidationError, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authorization.services import has_business_permission
from apps.businesses.models import Business
from apps.inventory.models import InventoryItem
from apps.products.models import Product
from .models import (
    Cart,
    CartItem,
    OfflinePaymentMethod,
    OfflinePaymentSubmission,
    Order,
    OrderItem,
)
from .serializers import (
    CartSerializer,
    CartItemInputSerializer,
    CheckoutInputSerializer,
    OfflinePaymentMethodSerializer,
    OfflinePaymentSubmissionSerializer,
    OrderSerializer,
)


def _cart(customer, business):
    cart, _ = Cart.objects.get_or_create(
        business=business,
        customer=customer,
        status=Cart.Status.ACTIVE,
        defaults={"currency": "RWF"},
    )
    return cart


class CartView(APIView):
    permission_classes = [IsAuthenticated]

    def get_business(self, business_id):
        return get_object_or_404(
            Business,
            pk=business_id,
            approval_status=Business.ApprovalStatus.APPROVED,
            publication_status=Business.PublicationStatus.PUBLISHED,
        )

    def get(self, request, business_id):
        business = self.get_business(business_id)
        cart = _cart(request.user, business)
        return Response(CartSerializer(cart).data)

    def post(self, request, business_id):
        business = self.get_business(business_id)
        serializer = CartItemInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = get_object_or_404(
            Product,
            pk=serializer.validated_data["product_id"],
            business=business,
            publication_status=Product.PublicationStatus.PUBLISHED,
            visibility=Product.Visibility.PUBLIC,
        )
        cart = _cart(request.user, business)
        with transaction.atomic():
            item, created = CartItem.objects.select_for_update().get_or_create(
                cart=cart,
                product=product,
                defaults={"quantity": serializer.validated_data["quantity"]},
            )
            if not created:
                item.quantity = min(item.quantity + serializer.validated_data["quantity"], 999)
                item.save(update_fields=["quantity", "updated_at"])
        cart.refresh_from_db()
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
        business = get_object_or_404(
            Business,
            pk=business_id,
            approval_status=Business.ApprovalStatus.APPROVED,
            publication_status=Business.PublicationStatus.PUBLISHED,
        )
        cart = get_object_or_404(
            Cart.objects.select_for_update(),
            business=business,
            customer=request.user,
            status=Cart.Status.ACTIVE,
        )
        items = list(cart.items.select_related("product").order_by("product_id"))
        if not items:
            raise ValidationError({"cart": "Cannot checkout an empty cart."})
        checkout_serializer = CheckoutInputSerializer(data=request.data)
        checkout_serializer.is_valid(raise_exception=True)
        name = checkout_serializer.validated_data["customer_name"].strip()
        email = checkout_serializer.validated_data["customer_email"].strip()
        address = checkout_serializer.validated_data["shipping_address"]
        subtotal = Decimal("0.00")
        for item in items:
            product = Product.objects.select_for_update().get(pk=item.product_id, business=business)
            if (
                product.publication_status != Product.PublicationStatus.PUBLISHED
                or product.visibility != Product.Visibility.PUBLIC
            ):
                raise ValidationError({"cart": f"{product.name} is no longer available."})
            if product.currency != cart.currency:
                raise ValidationError({"cart": "Products in one order must use the same currency."})
            subtotal += product.base_price * item.quantity
            stock = (
                InventoryItem.objects.select_for_update()
                .filter(business=business, product=product, variant__isnull=True)
                .first()
            )
            if stock is not None:
                available = stock.quantity_on_hand - stock.quantity_reserved
                if available < item.quantity:
                    raise ValidationError({"stock": f"Insufficient stock for {product.name}."})
                stock.quantity_reserved = F("quantity_reserved") + item.quantity
                stock.save(update_fields=["quantity_reserved", "updated_at"])
        order = Order.objects.create(
            number=f"ORD-{timezone.now():%Y%m%d}-{uuid.uuid4().hex[:10].upper()}",
            business=business,
            customer=request.user,
            currency=cart.currency,
            subtotal=subtotal,
            shipping_total=Decimal("0.00"),
            grand_total=subtotal,
            customer_name=name,
            customer_email=email,
            shipping_address=address,
        )
        for item in items:
            product = item.product
            OrderItem.objects.create(
                order=order,
                product=product,
                product_name=product.name,
                sku=product.sku,
                quantity=item.quantity,
                unit_price=product.base_price,
                line_total=product.base_price * item.quantity,
            )
        cart.status = Cart.Status.CONVERTED
        cart.save(update_fields=["status", "updated_at"])
        return Response(OrderSerializer(order).data, status=201)


class CustomerOrderListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        orders = (
            Order.objects.filter(customer=request.user)
            .prefetch_related("items", "payment_submissions")
            .order_by("-created_at")
        )
        return Response(OrderSerializer(orders, many=True).data)


class BusinessOrderListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "order.view"):
            raise PermissionDenied("Not authorized to view business orders.")
        orders = (
            Order.objects.filter(business=business)
            .select_related("business")
            .prefetch_related("items", "payment_submissions")
            .order_by("-created_at")[:100]
        )
        return Response(OrderSerializer(orders, many=True).data)


class BusinessPaymentMethodsView(APIView):
    permission_classes = [IsAuthenticated]

    def get_business(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "payment.manage"):
            raise PermissionDenied("Not authorized to manage payment instructions.")
        return business

    def get(self, request, business_id):
        business = self.get_business(request, business_id)
        methods = OfflinePaymentMethod.objects.filter(business=business).select_related("product")
        return Response(
            OfflinePaymentMethodSerializer(
                methods,
                many=True,
                context={"business": business},
            ).data
        )

    def post(self, request, business_id):
        business = self.get_business(request, business_id)
        serializer = OfflinePaymentMethodSerializer(
            data=request.data,
            context={"business": business},
        )
        serializer.is_valid(raise_exception=True)
        method = serializer.save(business=business)
        return Response(
            OfflinePaymentMethodSerializer(method, context={"business": business}).data,
            status=201,
        )


class BusinessPaymentMethodDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, business_id, method_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "payment.manage"):
            raise PermissionDenied("Not authorized to manage payment instructions.")
        method = get_object_or_404(OfflinePaymentMethod, pk=method_id, business=business)
        serializer = OfflinePaymentMethodSerializer(
            method,
            data=request.data,
            partial=True,
            context={"business": business},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(OfflinePaymentMethodSerializer(method, context={"business": business}).data)

    def delete(self, request, business_id, method_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "payment.manage"):
            raise PermissionDenied("Not authorized to manage payment instructions.")
        method = get_object_or_404(OfflinePaymentMethod, pk=method_id, business=business)
        method.is_active = False
        method.save(update_fields=["is_active", "updated_at"])
        return Response(status=204)


class OrderPaymentInstructionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, order_id):
        order = get_object_or_404(
            Order.objects.prefetch_related("items"),
            pk=order_id,
            customer=request.user,
        )
        result = []
        for item in order.items.all():
            methods = OfflinePaymentMethod.objects.filter(
                business=order.business,
                is_active=True,
                scope="PRODUCT",
                product=item.product,
            )
            if not methods.exists():
                methods = OfflinePaymentMethod.objects.filter(
                    business=order.business,
                    is_active=True,
                    scope="BUSINESS",
                    product__isnull=True,
                )
            result.append(
                {
                    "order_item_id": str(item.id),
                    "product_id": str(item.product_id),
                    "product_name": item.product_name,
                    "quantity": item.quantity,
                    "line_total": str(item.line_total),
                    "payment_methods": OfflinePaymentMethodSerializer(methods, many=True).data,
                }
            )
        return Response(
            {
                "order_id": str(order.id),
                "order_number": order.number,
                "amount_due": str(order.grand_total),
                "currency": order.currency,
                "items": result,
            }
        )


class SubmitOfflinePaymentView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, order_id):
        order = get_object_or_404(
            Order.objects.select_for_update(),
            pk=order_id,
            customer=request.user,
        )
        if order.status != Order.Status.PENDING_PAYMENT:
            raise ValidationError({"order": "This order is not awaiting payment."})
        serializer = OfflinePaymentSubmissionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        method = get_object_or_404(
            OfflinePaymentMethod,
            pk=serializer.validated_data["payment_method"].id,
            business=order.business,
            is_active=True,
        )
        amount = serializer.validated_data.get("amount")
        if method.scope == OfflinePaymentMethod.Scope.PRODUCT and order.items.count() != 1:
            raise ValidationError(
                {
                    "payment_method": (
                        "Product-specific payment codes can only be used for single-product "
                        "orders. Configure a business-level method for multi-product orders."
                    )
                }
            )
        if (
            method.scope == OfflinePaymentMethod.Scope.PRODUCT
            and not order.items.filter(product_id=method.product_id).exists()
        ):
            raise ValidationError(
                {"payment_method": "This product payment method does not belong to this order."}
            )
        if amount != order.grand_total:
            raise ValidationError({"amount": "Submitted amount must equal the order total."})
        if (
            method.scope == OfflinePaymentMethod.Scope.PRODUCT
            and not order.items.filter(
                product__in=Product.objects.filter(pk=method.product_id)
            ).exists()
        ):
            raise ValidationError(
                {
                    "payment_method": (
                        "This product-specific payment method is not applicable to this order."
                    )
                }
            )
        submission = serializer.save(order=order, customer=request.user, payment_method=method)
        return Response(OfflinePaymentSubmissionSerializer(submission).data, status=201)


class BusinessPaymentSubmissionListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "payment.verify"):
            raise PermissionDenied("Not authorized to review payments.")
        rows = (
            OfflinePaymentSubmission.objects.filter(order__business=business)
            .select_related("order", "payment_method", "customer")
            .order_by("-created_at")[:100]
        )
        return Response(OfflinePaymentSubmissionSerializer(rows, many=True).data)


class ReviewOfflinePaymentView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, business_id, payment_id, action):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "payment.verify"):
            raise PermissionDenied("Not authorized to verify payments.")
        payment = get_object_or_404(
            OfflinePaymentSubmission.objects.select_for_update(),
            pk=payment_id,
            order__business=business,
        )
        if payment.status != OfflinePaymentSubmission.Status.SUBMITTED:
            raise ValidationError({"payment": "This payment has already been reviewed."})
        if action not in ("verify", "reject"):
            raise ValidationError({"action": "Action must be verify or reject."})
        payment.status = (
            OfflinePaymentSubmission.Status.VERIFIED
            if action == "verify"
            else OfflinePaymentSubmission.Status.REJECTED
        )
        payment.reviewed_by = request.user
        payment.reviewed_at = timezone.now()
        payment.review_note = str(request.data.get("note", ""))[:500]
        payment.save(update_fields=["status", "reviewed_by", "reviewed_at", "review_note"])
        if action == "verify":
            payment.order.status = Order.Status.CONFIRMED
            payment.order.save(update_fields=["status", "updated_at"])
        return Response(OfflinePaymentSubmissionSerializer(payment).data)


@never_cache
def business_payment_settings_page(request, business_id):
    business = get_object_or_404(Business, pk=business_id)
    return render(
        request,
        "business/payment-settings.html",
        {"business": business, "business_id": str(business.id), "active_nav": "payments"},
    )



@never_cache
def business_payment_reviews_page(request, business_id):
    business = get_object_or_404(Business, pk=business_id)
    return render(
        request,
        "business/payment-reviews.html",
        {"business": business, "business_id": str(business.id), "active_nav": "payment-reviews"},
    )

def customer_order_payment_page(request, order_id):
    return render(request, "commerce/order-payment.html", {"order_id": str(order_id)})


class CustomerCartView(APIView):
    """Return the signed-in customer's active carts grouped by business."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        carts = (
            Cart.objects.filter(
                customer=request.user,
                status=Cart.Status.ACTIVE,
                items__isnull=False,
            )
            .select_related("business")
            .prefetch_related("items__product")
            .distinct()
            .order_by("-updated_at")
        )
        return Response({"carts": CartSerializer(carts, many=True).data})


class CartItemDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, item_id):
        item = get_object_or_404(
            CartItem.objects.select_related("cart", "cart__business", "product"),
            pk=item_id,
            cart__customer=request.user,
            cart__status=Cart.Status.ACTIVE,
        )
        quantity = request.data.get("quantity")
        if (
            isinstance(quantity, bool)
            or not str(quantity).isdigit()
            or not 1 <= int(quantity) <= 999
        ):
            raise ValidationError(
                {"quantity": "Quantity must be a whole number between 1 and 999."}
            )
        available = (
            item.product.publication_status == Product.PublicationStatus.PUBLISHED
            and item.product.visibility == Product.Visibility.PUBLIC
        )
        if not available:
            raise ValidationError({"product": "This product is no longer available."})
        item.quantity = int(quantity)
        item.save(update_fields=["quantity", "updated_at"])
        return Response(CartSerializer(item.cart).data)

    def delete(self, request, item_id):
        item = get_object_or_404(
            CartItem.objects.select_related("cart"),
            pk=item_id,
            cart__customer=request.user,
            cart__status=Cart.Status.ACTIVE,
        )
        cart = item.cart
        item.delete()
        return Response(CartSerializer(cart).data)


class CustomerOrderDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, order_id):
        order = get_object_or_404(
            Order.objects.prefetch_related("items", "payment_submissions"),
            pk=order_id,
            customer=request.user,
        )
        data = OrderSerializer(order).data
        data["payments"] = OfflinePaymentSubmissionSerializer(
            order.payment_submissions.all(), many=True
        ).data
        return Response(data)


def customer_cart_page(request):
    return render(request, "commerce/cart.html")


def customer_checkout_page(request, business_id):
    business = get_object_or_404(
        Business,
        pk=business_id,
        approval_status=Business.ApprovalStatus.APPROVED,
        publication_status=Business.PublicationStatus.PUBLISHED,
    )
    return render(request, "commerce/checkout.html", {"business": business})


def customer_orders_page(request):
    return render(request, "commerce/orders.html")


def customer_order_tracking_page(request, order_id):
    return render(request, "commerce/order-tracking.html", {"order_id": str(order_id)})
