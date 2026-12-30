# from rest_framework import serializers

# from .models import Category


# class CategorySerializer(serializers.ModelSerializer):
#     class Meta:
#         model = Category
#         fields = (
#             "id",
#             "name",
#             "slug",
#             "parent",
#             "description",
#             "publication_status",
#             "visibility",
#             "sort_order",
#             "seo_title",
#             "seo_description",
#             "created_at",
#             "updated_at",
#         )
#         read_only_fields = ("id", "slug", "created_at", "updated_at")

#     def validate_name(self, value):
#         if len(value.strip()) < 2:
#             raise serializers.ValidationError("Category name is too short.")
#         return value.strip()
from decimal import Decimal

from rest_framework import serializers

from apps.businesses.models import Business
from apps.products.models import Product
from apps.products.serializers import ProductSerializer


class CatalogBusinessHeaderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Business
        fields = (
            "id",
            "name",
            "slug",
            "description",
            "contact_email",
            "contact_phone",
            "country",
            "city",
            "address",
            "approval_status",
            "publication_status",
        )


class CatalogProductSerializer(ProductSerializer):
    business_id = serializers.UUIDField(source="business.id", read_only=True)
    business_name = serializers.CharField(source="business.name", read_only=True)
    business_slug = serializers.CharField(source="business.slug", read_only=True)

    category_ids = serializers.SerializerMethodField()
    primary_image = serializers.SerializerMethodField()
    images = serializers.SerializerMethodField()

    stock_quantity = serializers.SerializerMethodField()
    in_stock = serializers.SerializerMethodField()
    availability = serializers.SerializerMethodField()

    effective_price = serializers.SerializerMethodField()
    promo_price = serializers.SerializerMethodField()

    variants = serializers.SerializerMethodField()

    class Meta(ProductSerializer.Meta):
        fields = ProductSerializer.Meta.fields + (
            "business_id",
            "business_name",
            "business_slug",
            "category_ids",
            "primary_image",
            "images",
            "stock_quantity",
            "in_stock",
            "availability",
            "effective_price",
            "promo_price",
            "variants",
        )

    def get_category_ids(self, obj: Product) -> list[str]:
        if hasattr(obj, "category_links"):
            return [str(cid) for cid in obj.category_links.values_list("category_id", flat=True)]
        return []

    def _media_items(self, obj: Product) -> list[dict]:
        # Adjust candidate relation name once apps/product_media/models.py is confirmed.
        for attr in ("media_items", "media", "images", "productmedia_set"):
            rel = getattr(obj, attr, None)
            if rel is not None and hasattr(rel, "all"):
                items = []
                for m in rel.all():
                    url = (
                        getattr(m, "url", None)
                        or getattr(m, "file_url", None)
                        or getattr(m, "storage_key", None)
                    )
                    if not url:
                        continue
                    items.append(
                        {
                            "id": str(getattr(m, "id", "")),
                            "url": url,
                            "storage_key": getattr(m, "storage_key", None),
                            "mime_type": getattr(m, "mime_type", None),
                            "alt_text": getattr(m, "alt_text", ""),
                            "is_primary": bool(getattr(m, "is_primary", False)),
                            "processing_status": getattr(m, "processing_status", None),
                        }
                    )
                return items
        return []

    def get_images(self, obj: Product) -> list[dict]:
        return self._media_items(obj)

    def get_primary_image(self, obj: Product) -> str | None:
        items = self._media_items(obj)
        for item in items:
            if item.get("is_primary"):
                return item.get("url")
        return items[0]["url"] if items else None

    def _total_available_stock(self, obj: Product) -> int | None:
        # Adjust candidate relation name once apps/inventory/models.py is confirmed.
        for attr in ("inventory_items", "inventoryitem_set"):
            rel = getattr(obj, attr, None)
            if rel is not None and hasattr(rel, "all"):
                total = 0
                found = False
                for inv in rel.all():
                    found = True
                    avail = getattr(inv, "quantity_available", None)
                    if avail is None:
                        on_hand = int(getattr(inv, "quantity_on_hand", 0) or 0)
                        reserved = int(getattr(inv, "quantity_reserved", 0) or 0)
                        avail = max(0, on_hand - reserved)
                    total += int(avail or 0)
                if found:
                    return total
        return None

    def get_stock_quantity(self, obj: Product) -> int | None:
        return self._total_available_stock(obj)

    def get_in_stock(self, obj: Product) -> bool:
        qty = self._total_available_stock(obj)
        return bool(qty is not None and qty > 0)

    def get_availability(self, obj: Product) -> str:
        qty = self._total_available_stock(obj)
        if qty is None:
            return "UNKNOWN"
        if qty <= 0:
            return "OUT_OF_STOCK"
        if qty <= 5:
            return "LOW_STOCK"
        return "IN_STOCK"

    def get_promo_price(self, obj: Product) -> str | None:
        # Hook up pricing/promo service here if needed.
        return None

    def get_effective_price(self, obj: Product) -> str:
        promo = self.get_promo_price(obj)
        if promo is not None:
            return str(promo)
        return str(obj.base_price if obj.base_price is not None else Decimal("0.00"))

    def get_variants(self, obj: Product) -> list[dict]:
        # Adjust candidate relation name once apps/variants/models.py is confirmed.
        for attr in ("variants", "productvariant_set"):
            rel = getattr(obj, attr, None)
            if rel is not None and hasattr(rel, "all"):
                result = []
                for v in rel.all():
                    result.append(
                        {
                            "id": str(getattr(v, "id", "")),
                            "name": getattr(v, "name", ""),
                            "sku": getattr(v, "sku", ""),
                            "price": str(getattr(v, "price", obj.base_price)),
                            "attributes": getattr(v, "attributes", {}) or {},
                        }
                    )
                return result
        return []


class PublicBusinessCatalogResponseSerializer(serializers.Serializer):
    business = CatalogBusinessHeaderSerializer()
    products = CatalogProductSerializer(many=True)