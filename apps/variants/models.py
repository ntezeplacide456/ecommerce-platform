import uuid

from django.core.validators import MinValueValidator
from django.db import models


class ProductVariant(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(
        "products.Product", on_delete=models.CASCADE, related_name="variants"
    )
    name = models.CharField(max_length=200, blank=True)
    sku = models.CharField(max_length=100)
    barcode = models.CharField(max_length=100, blank=True)
    price_adjustment = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    explicit_price = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(0)],
    )
    weight = models.DecimalField(max_digits=10, decimal_places=3, null=True, blank=True)
    dimensions = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("product", "sku"), name="unique_variant_sku_per_product"),
        ]
        indexes = [
            models.Index(fields=("product", "is_active"), name="variant_product_active_idx"),
        ]

    def save(self, *args, **kwargs):
        if not self.sku:
            product_prefix = str(self.product_id).replace("-", "")[:6].upper()
            self.sku = f"VAR-{product_prefix}-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)


class VariantAttributeValue(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    variant = models.ForeignKey(
        ProductVariant, on_delete=models.CASCADE, related_name="attribute_values"
    )
    attribute_value = models.ForeignKey(
        "attributes.AttributeValue", on_delete=models.PROTECT, related_name="variant_links"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("variant", "attribute_value"), name="unique_variant_attribute_value"),
        ]
