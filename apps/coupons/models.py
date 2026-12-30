import uuid

from django.conf import settings
from django.db import models


class Coupon(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    business = models.ForeignKey(
        "businesses.Business",
        on_delete=models.CASCADE,
        related_name="coupons",
    )
    promotion = models.ForeignKey(
        "promotions.Promotion",
        on_delete=models.PROTECT,
        related_name="coupons",
    )
    code = models.CharField(max_length=64)
    normalized_code = models.CharField(max_length=64)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    usage_limit = models.PositiveIntegerField(null=True, blank=True)
    usage_limit_per_customer = models.PositiveIntegerField(null=True, blank=True)
    minimum_subtotal = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("business", "normalized_code"),
                name="unique_coupon_code_per_business",
            ),
            models.CheckConstraint(
                condition=models.Q(starts_at__lt=models.F("ends_at")),
                name="coupon_starts_before_ends",
            ),
        ]
        indexes = [
            models.Index(
                fields=("business", "normalized_code"),
                name="coupon_business_code_idx",
            ),
        ]

    def save(self, *args, **kwargs):
        self.normalized_code = self.code.strip().upper()
        self.code = self.normalized_code
        super().save(*args, **kwargs)


class CouponRedemption(models.Model):
    class Status(models.TextChoices):
        RESERVED = "RESERVED", "Reserved"
        COMMITTED = "COMMITTED", "Committed"
        RELEASED = "RELEASED", "Released"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    business = models.ForeignKey(
        "businesses.Business",
        on_delete=models.CASCADE,
        related_name="coupon_redemptions",
    )
    coupon = models.ForeignKey(
        Coupon,
        on_delete=models.PROTECT,
        related_name="redemptions",
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="coupon_redemptions",
    )
    reference = models.CharField(max_length=255)
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.RESERVED,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    committed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("coupon", "reference"),
                condition=models.Q(status="COMMITTED"),
                name="unique_committed_coupon_reference",
            ),
        ]
        indexes = [
            models.Index(
                fields=("coupon", "customer", "status"),
                name="coupon_customer_status_idx",
            ),
        ]
