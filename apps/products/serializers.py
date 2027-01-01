from decimal import Decimal

from rest_framework import serializers

from .models import Product


class ProductSerializer(serializers.ModelSerializer):
    category_ids = serializers.SerializerMethodField()
    primary_image = serializers.SerializerMethodField()
    assigned_attribute_ids = serializers.SerializerMethodField()
    assigned_promotion_ids = serializers.SerializerMethodField()
    promotion_ids = serializers.ListField(child=serializers.UUIDField(), required=False, write_only=True)
    attribute_ids = serializers.ListField(child=serializers.UUIDField(), required=False, write_only=True)

    class Meta:
        model = Product
        fields = (
            "id",
            "name",
            "slug",
            "sku",
            "short_description",
            "description",
            "brand",
            "base_price",
            "currency",
            "publication_status",
            "visibility",
            "product_type",
            "metadata",
            "seo_title",
            "seo_description",
            "category_ids",
            "primary_image",
            "assigned_attribute_ids",
            "assigned_promotion_ids",
            "promotion_ids",
            "attribute_ids",
            "published_at",
            "archived_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "sku",
            "category_ids",
            "primary_image",
            "publication_status",
            "published_at",
            "archived_at",
            "created_at",
            "updated_at",
        )

    def get_category_ids(self, obj):
        return [str(link.category_id) for link in obj.category_links.all()]

    def get_assigned_promotion_ids(self, obj):
        return [str(link.promotion_id) for link in obj.promotionproduct_set.all()]

    def get_assigned_attribute_ids(self, obj):
        return [str(link.attribute_id) for link in obj.attribute_links.all()]

    def get_primary_image(self, obj):
        media = obj.media.filter(is_primary=True).first()
        return media.url if media else None

    def validate_slug(self, value):
        from django.utils.text import slugify

        cleaned = slugify(value)
        if not cleaned:
            raise serializers.ValidationError("Enter a valid SEO slug.")
        return cleaned[:260]

    def validate_name(self, value):
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise serializers.ValidationError("Product name is too short.")
        return cleaned

    def validate_base_price(self, value):
        if value < Decimal("0"):
            raise serializers.ValidationError("Base price cannot be negative.")
        return value

    def validate_metadata(self, value):
        if len(str(value)) > 10000:
            raise serializers.ValidationError("Metadata is too large.")
        return value


class ProductCreateSerializer(ProductSerializer):
    category_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
        write_only=True,
        help_text="Optional list of shared platform category IDs.",
    )

    class Meta(ProductSerializer.Meta):
        fields = ProductSerializer.Meta.fields
        read_only_fields = ProductSerializer.Meta.read_only_fields
