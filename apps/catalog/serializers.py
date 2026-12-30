from decimal import Decimal
from urllib.parse import urljoin

from django.conf import settings
from rest_framework import serializers

from apps.businesses.models import Business
from apps.product_media.models import ProductMedia
from apps.products.models import Product
from apps.products.serializers import ProductSerializer
from apps.variants.models import ProductVariant


def build_media_url(storage_key: str | None) -> str | None:
    if not storage_key:
        return None
    if storage_key.startswith(("http://", "https://")):
        return storage_key
    custom_domain = getattr(settings, "AWS_S3_CUSTOM_DOMAIN", None)
    if custom_domain:
        scheme = "https" if not custom_domain.startswith(("http://", "https://")) else ""
        base = f"{scheme}://{custom_domain}".rstrip("/") + "/" if scheme else custom_domain.rstrip("/") + "/"
        return urljoin(base, storage_key.lstrip("/"))
    media_url = getattr(settings, "MEDIA_URL", "/media/")
    return urljoin(media_url if media_url.endswith("/") else f"{media_url}/", storage_key.lstrip("/"))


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


class CatalogVariantSerializer(serializers.ModelSerializer):
    effective_price = serializers.SerializerMethodField()
    stock_quantity = serializers.SerializerMethodField()
    in_stock = serializers.SerializerMethodField()
    attributes = serializers.SerializerMethodField()

    class Meta:
        model = ProductVariant
        fields = (
            "id",
            "sku",
            "barcode",
            "price_adjustment",
            "explicit_price",
            "effective_price",
            "weight",
            "dimensions",
            "is_active",
            "stock_quantity",
            "in_stock",
            "attributes",
        )

    def _inventory_available(self, obj: ProductVariant) -> int:
        inv = getattr(obj, "inventory", None)
        if inv is None:
            return 0
        return max(0, int(inv.quantity_on_hand) - int(inv.quantity_reserved))

    def get_effective_price(self, obj: ProductVariant) -> str:
        if obj.explicit_price is not None:
            return str(obj.explicit_price)
        base = obj.product.base_price if obj.product_id and obj.product.base_price is not None else Decimal("0.00")
        return str(max(Decimal("0.00"), base + (obj.price_adjustment or Decimal("0.00"))))

    def get_stock_quantity(self, obj: ProductVariant) -> int:
        return self._inventory_available(obj)

    def get_in_stock(self, obj: ProductVariant) -> bool:
        return self._inventory_available(obj) > 0

    def get_attributes(self, obj: ProductVariant) -> list[dict]:
        prefetched = getattr(obj, "_prefetched_objects_cache", {}).get("attribute_values")
        links = prefetched if prefetched is not None else obj.attribute_values.select_related("attribute_value")
        return [
            {
                "id": str(link.attribute_value_id),
                "value": getattr(link.attribute_value, "value", str(link.attribute_value_id)),
            }
            for link in links
        ]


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
        prefetched = getattr(obj, "_prefetched_objects_cache", {}).get("category_links")
        if prefetched is not None:
            return [str(link.category_id) for link in prefetched]
        return [str(cid) for cid in obj.category_links.values_list("category_id", flat=True)]

    def _ready_media(self, obj: Product) -> list[ProductMedia]:
        prefetched = getattr(obj, "_prefetched_objects_cache", {}).get("media")
        items = list(prefetched) if prefetched is not None else list(obj.media.all())
        ready = [
            m
            for m in items
            if m.media_type == ProductMedia.MediaType.IMAGE
            and m.processing_status == ProductMedia.ProcessingStatus.READY
        ]
        ready.sort(key=lambda m: (0 if m.is_primary else 1, m.sort_order, m.created_at))
        return ready

    def get_images(self, obj: Product) -> list[dict]:
        return [
            {
                "id": str(m.id),
                "url": build_media_url(m.storage_key),
                "storage_key": m.storage_key,
                "mime_type": m.mime_type,
                "alt_text": m.alt_text,
                "caption": m.caption,
                "is_primary": m.is_primary,
                "sort_order": m.sort_order,
                "width": m.width,
                "height": m.height,
            }
            for m in self._ready_media(obj)
        ]

    def get_primary_image(self, obj: Product) -> str | None:
        ready = self._ready_media(obj)
        return build_media_url(ready[0].storage_key) if ready else None

    def _total_available_stock(self, obj: Product) -> int:
        prefetched_inv = getattr(obj, "_prefetched_objects_cache", {}).get("inventory_items")
        items = list(prefetched_inv) if prefetched_inv is not None else list(obj.inventory_items.all())
        if items:
            return sum(max(0, int(i.quantity_on_hand) - int(i.quantity_reserved)) for i in items)

        prefetched_variants = getattr(obj, "_prefetched_objects_cache", {}).get("variants")
        variants = list(prefetched_variants) if prefetched_variants is not None else list(obj.variants.filter(is_active=True))
        total = 0
        for v in variants:
            inv = getattr(v, "inventory", None)
            if inv is not None:
                total += max(0, int(inv.quantity_on_hand) - int(inv.quantity_reserved))
        return total

    def get_stock_quantity(self, obj: Product) -> int:
        return self._total_available_stock(obj)

    def get_in_stock(self, obj: Product) -> bool:
        return self._total_available_stock(obj) > 0

    def get_availability(self, obj: Product) -> str:
        qty = self._total_available_stock(obj)
        if qty <= 0:
            return "OUT_OF_STOCK"
        if qty <= 5:
            return "LOW_STOCK"
        return "IN_STOCK"

    def get_promo_price(self, obj: Product) -> str | None:
        return None

    def get_effective_price(self, obj: Product) -> str:
        promo = self.get_promo_price(obj)
        if promo is not None:
            return str(promo)
        return str(obj.base_price if obj.base_price is not None else Decimal("0.00"))

    def get_variants(self, obj: Product) -> list[dict]:
        prefetched = getattr(obj, "_prefetched_objects_cache", {}).get("variants")
        variants = (
            [v for v in prefetched if v.is_active]
            if prefetched is not None
            else list(obj.variants.filter(is_active=True))
        )
        return CatalogVariantSerializer(variants, many=True).data