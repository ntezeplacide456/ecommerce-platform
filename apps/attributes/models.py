import uuid

from django.db import models


class Attribute(models.Model):
    class DataType(models.TextChoices):
        TEXT = "TEXT", "Text"
        NUMBER = "NUMBER", "Number"
        BOOLEAN = "BOOLEAN", "Boolean"
        COLOR = "COLOR", "Color"
        SELECT = "SELECT", "Select"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    business = models.ForeignKey(
        "businesses.Business",
        on_delete=models.CASCADE,
        related_name="product_attributes",
    )
    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=180)
    data_type = models.CharField(max_length=16, choices=DataType.choices)
    is_variant_attribute = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("business", "slug"), name="unique_attribute_slug_per_business"
            ),
        ]


class AttributeValue(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    attribute = models.ForeignKey(Attribute, on_delete=models.CASCADE, related_name="values")
    value = models.CharField(max_length=255)
    display_label = models.CharField(max_length=255)
    sort_order = models.PositiveIntegerField(default=0)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("attribute", "value"), name="unique_attribute_value"),
        ]
        ordering = ("sort_order", "value")
