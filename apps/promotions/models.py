import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Promotion(models.Model):
    class PromotionType(models.TextChoices):
        PRODUCT = "PRODUCT", "Product"
        VARIANT = "VARIANT", "Variant"
        CATEGORY = "CATEGORY", "Category"
        BUSINESS_WIDE = "BUSINESS_WIDE", "Business wide"
        CUSTOMER_SPECIFIC = "CUSTOMER_SPECIFIC", "Customer specific"
        FIRST_PURCHASE = "FIRST_PURCHASE", "First purchase"
        QUANTITY_BASED = "QUANTITY_BASED", "Quantity based"

    class DiscountType(models.TextChoices):
        PERCENTAGE = "PERCENTAGE", "Percentage"
        FIXED_AMOUNT = "FIXED_AMOUNT", "Fixed amount"
        FIXED_PRICE = "FIXED_PRICE", "Fixed price"

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SCHEDULED = "SCHEDULED", "Scheduled"
        ACTIVE = "ACTIVE", "Active"
        PAUSED = "PAUSED", "Paused"
        EXPIRED = "EXPIRED", "Expired"
        CANCELLED = "CANCELLED", "Cancelled"

    class StackingPolicy(models.TextChoices):
        EXCLUSIVE = "EXCLUSIVE", "Exclusive"
        STACKABLE = "STACKABLE", "Stackable"
        BEST_DISCOUNT = "BEST_DISCOUNT", "Best discount"
        PRIORITY_BASED = "PRIORITY_BASED", "Priority based"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    business = models.ForeignKey(
        "businesses.Business",
        on_delete=models.CASCADE,
        related_name="promotions",
    )
    campaign = models.ForeignKey(
        "campaigns.Campaign",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="promotions",
    )
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    promotion_type = models.CharField(max_length=32, choices=PromotionType.choices)
    discount_type = models.CharField(max_length=32, choices=DiscountType.choices)
    discount_value = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    maximum_discount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )
    minimum_subtotal = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    priority = models.PositiveIntegerField(default=100)
    stacking_policy = models.CharField(
        max_length=16,
        choices=StackingPolicy.choices,
        default=StackingPolicy.PRIORITY_BASED,
    )
    is_stackable = models.BooleanField(default=True)
    usage_limit = models.PositiveIntegerField(null=True, blank=True)
    usage_limit_per_customer = models.PositiveIntegerField(null=True, blank=True)
    quantity_minimum = models.PositiveIntegerField(default=1)
    quantity_step = models.PositiveIntegerField(default=1)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_promotions",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="updated_promotions",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(starts_at__lt=models.F("ends_at")),
                name="promotion_starts_before_ends",
            ),
            models.CheckConstraint(
                condition=~models.Q(discount_type="PERCENTAGE")
                | models.Q(discount_value__gte=0, discount_value__lte=100),
                name="promotion_percentage_range",
            ),
        ]
        indexes = [
            models.Index(
                fields=("business", "status", "starts_at", "ends_at"),
                name="promotion_business_time_idx",
            ),
            models.Index(fields=("business", "priority"), name="promotion_priority_idx"),
        ]
        ordering = ("priority", "id")


class PromotionProduct(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    promotion = models.ForeignKey(
        Promotion, on_delete=models.CASCADE, related_name="product_targets"
    )
    product = models.ForeignKey("products.Product", on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("promotion", "product"),
                name="unique_promotion_product",
            ),
        ]


class PromotionVariant(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    promotion = models.ForeignKey(
        Promotion, on_delete=models.CASCADE, related_name="variant_targets"
    )
    variant = models.ForeignKey("variants.ProductVariant", on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("promotion", "variant"),
                name="unique_promotion_variant",
            ),
        ]


class PromotionCategory(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    promotion = models.ForeignKey(
        Promotion, on_delete=models.CASCADE, related_name="category_targets"
    )
    category = models.ForeignKey("categories.Category", on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("promotion", "category"),
                name="unique_promotion_category",
            ),
        ]


class PromotionCustomer(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    promotion = models.ForeignKey(
        Promotion, on_delete=models.CASCADE, related_name="customer_targets"
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="targeted_promotions",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("promotion", "customer"),
                name="unique_promotion_customer",
            ),
        ]
