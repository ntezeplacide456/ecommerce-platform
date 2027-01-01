import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils.text import slugify


class Product(models.Model):
    class ProductType(models.TextChoices):
        SIMPLE = "SIMPLE", "Simple"
        VARIABLE = "VARIABLE", "Variable"

    class PublicationStatus(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PUBLISHED = "PUBLISHED", "Published"
        UNPUBLISHED = "UNPUBLISHED", "Unpublished"
        ARCHIVED = "ARCHIVED", "Archived"

    class Visibility(models.TextChoices):
        PUBLIC = "PUBLIC", "Public"
        HIDDEN = "HIDDEN", "Hidden"
        RESTRICTED = "RESTRICTED", "Restricted"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    business = models.ForeignKey("businesses.Business", on_delete=models.CASCADE, related_name="products")
    name = models.CharField(max_length=240)
    slug = models.SlugField(max_length=260)
    sku = models.CharField(max_length=100, blank=True)
    short_description = models.CharField(max_length=500, blank=True)
    description = models.TextField(blank=True)
    brand = models.CharField(max_length=150, blank=True)
    base_price = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(0)])
    currency = models.CharField(max_length=3, default="RWF")
    publication_status = models.CharField(max_length=16, choices=PublicationStatus.choices, default=PublicationStatus.DRAFT)
    visibility = models.CharField(max_length=16, choices=Visibility.choices, default=Visibility.PUBLIC)
    product_type = models.CharField(max_length=16, choices=ProductType.choices, default=ProductType.SIMPLE)
    metadata = models.JSONField(default=dict, blank=True)
    seo_title = models.CharField(max_length=200, blank=True)
    seo_description = models.CharField(max_length=500, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_products")
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="updated_products")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(null=True, blank=True)
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("business", "slug"), name="unique_product_slug_per_business"),
            models.UniqueConstraint(fields=("business", "sku"), condition=~models.Q(sku=""), name="unique_product_sku_per_business"),
            models.CheckConstraint(condition=models.Q(base_price__gte=0), name="product_base_price_nonnegative"),
        ]
        indexes = [
            models.Index(fields=("business", "publication_status"), name="product_business_status_idx"),
            models.Index(fields=("business", "slug"), name="product_business_slug_idx"),
        ]
        ordering = ("-created_at",)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        if not self.sku:
            self.sku = f"SKU-{uuid.uuid4().hex[:12].upper()}"
        super().save(*args, **kwargs)


class ProductCategory(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="category_links")
    category = models.ForeignKey("categories.Category", on_delete=models.CASCADE, related_name="product_links")
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("product", "category"), name="unique_product_category"),
        ]


class ProductAttribute(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="attribute_links"
    )
    attribute = models.ForeignKey(
        "attributes.Attribute", on_delete=models.PROTECT, related_name="product_links"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("product", "attribute"),
                name="unique_product_attribute",
            ),
        ]
