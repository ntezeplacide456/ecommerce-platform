import uuid
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


class Cart(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        CONVERTED = "CONVERTED", "Converted"
        ABANDONED = "ABANDONED", "Abandoned"
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    business = models.ForeignKey(
        "businesses.Business", on_delete=models.CASCADE, related_name="carts"
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="shopping_carts"
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    currency = models.CharField(max_length=3, default="RWF")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("business", "customer"),
                condition=Q(status="ACTIVE"),
                name="unique_active_cart_business_customer",
            )
        ]
        indexes = [
            models.Index(
                fields=("business", "customer", "status"),
                name="cart_business_customer_idx",
            )
        ]


class CartItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(
        "products.Product", on_delete=models.PROTECT, related_name="cart_items"
    )
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("cart", "product"), name="unique_product_per_cart"),
            models.CheckConstraint(
                condition=Q(quantity__gte=1), name="cart_item_quantity_positive"
            ),
        ]


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING_PAYMENT = "PENDING_PAYMENT", "Pending payment"
        CONFIRMED = "CONFIRMED", "Confirmed"
        PROCESSING = "PROCESSING", "Processing"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    number = models.CharField(max_length=32, unique=True)
    business = models.ForeignKey(
        "businesses.Business", on_delete=models.PROTECT, related_name="orders"
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders"
    )
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.PENDING_PAYMENT)
    currency = models.CharField(max_length=3, default="RWF")
    subtotal = models.DecimalField(max_digits=14, decimal_places=2)
    shipping_total = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    grand_total = models.DecimalField(max_digits=14, decimal_places=2)
    customer_name = models.CharField(max_length=200)
    customer_email = models.EmailField()
    shipping_address = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        indexes = [
            models.Index(
                fields=("business", "status", "created_at"),
                name="order_business_status_idx",
            ),
            models.Index(
                fields=("customer", "created_at"),
                name="order_customer_created_idx",
            ),
        ]


class OrderItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(
        "products.Product", on_delete=models.PROTECT, related_name="order_items"
    )
    product_name = models.CharField(max_length=240)
    sku = models.CharField(max_length=100, blank=True)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(max_digits=14, decimal_places=2)
    line_total = models.DecimalField(max_digits=14, decimal_places=2)
    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gte=1), name="order_item_quantity_positive"
            )
        ]


class OfflinePaymentMethod(models.Model):
    class Scope(models.TextChoices):
        BUSINESS = "BUSINESS", "Business"
        PRODUCT = "PRODUCT", "Product"

    class MethodType(models.TextChoices):
        MOBILE_MONEY = "MOBILE_MONEY", "Mobile money"
        MOMO_PAY = "MOMO_PAY", "MoMo Pay"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    business = models.ForeignKey(
        "businesses.Business",
        on_delete=models.CASCADE,
        related_name="offline_payment_methods",
    )
    product = models.ForeignKey(
        "products.Product",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="offline_payment_methods",
    )
    scope = models.CharField(max_length=16, choices=Scope.choices, default=Scope.BUSINESS)
    method_type = models.CharField(
        max_length=20,
        choices=MethodType.choices,
        default=MethodType.MOBILE_MONEY,
    )
    recipient_name = models.CharField(max_length=200)
    phone_number = models.CharField(max_length=32, blank=True)
    payment_code = models.CharField(max_length=80, blank=True)
    instructions = models.CharField(max_length=500, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(scope="BUSINESS", product__isnull=True)
                    | Q(scope="PRODUCT", product__isnull=False)
                ),
                name="offline_payment_scope_product_consistent",
            ),
        ]

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.product_id and self.product.business_id != self.business_id:
            raise ValidationError(
                {"product": "Payment method product must belong to this business."}
            )
        if self.method_type == self.MethodType.MOBILE_MONEY and not self.phone_number:
            raise ValidationError({"phone_number": "A phone number is required for mobile money."})
        if self.method_type == self.MethodType.MOMO_PAY and not self.payment_code:
            raise ValidationError({"payment_code": "A MoMo Pay code is required."})


class OfflinePaymentSubmission(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Submitted"
        VERIFIED = "VERIFIED", "Verified"
        REJECTED = "REJECTED", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="payment_submissions")
    payment_method = models.ForeignKey(
        OfflinePaymentMethod, on_delete=models.PROTECT, related_name="submissions"
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="offline_payment_submissions",
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    payer_phone = models.CharField(max_length=32, blank=True)
    transaction_reference = models.CharField(max_length=120)
    proof_url = models.URLField(max_length=1000, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.SUBMITTED)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="reviewed_offline_payments",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_note = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("order", "transaction_reference"),
                name="unique_order_payment_reference",
            ),
        ]
        indexes = [
            models.Index(
                fields=("order", "status"), name="off_pay_order_status_idx"
            )
        ]
# off_pay_order_status_idx