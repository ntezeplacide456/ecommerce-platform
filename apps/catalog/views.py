
from django.core.cache import cache
from django.db.models import Prefetch, Q
from django.shortcuts import get_object_or_404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.businesses.models import Business
from apps.categories.models import Category
from apps.product_media.models import ProductMedia
from apps.products.models import Product
from apps.variants.models import ProductVariant, VariantAttributeValue

from .serializers import CatalogBusinessHeaderSerializer, CatalogProductSerializer

CATALOG_CACHE_VERSION_KEY = "catalog:public:version"

ALLOWED_ORDERING_FIELDS = {
    "published_at": "published_at",
    "-published_at": "-published_at",
    "base_price": "base_price",
    "-base_price": "-base_price",
    "name": "name",
    "-name": "-name",
    "created_at": "created_at",
    "-created_at": "-created_at",
}


def _catalog_version() -> int:
    version = cache.get(CATALOG_CACHE_VERSION_KEY)
    if version is None:
        version = 1
        cache.set(CATALOG_CACHE_VERSION_KEY, version, timeout=None)
    return version


def _catalog_queryset():
    return (
        Product.objects.select_related("business")
        .prefetch_related(
            "category_links",
            "inventory_items",
            Prefetch(
                "media",
                queryset=ProductMedia.objects.filter(
                    media_type=ProductMedia.MediaType.IMAGE,
                    processing_status=ProductMedia.ProcessingStatus.READY,
                ).order_by("-is_primary", "sort_order", "created_at"),
            ),
            Prefetch(
                "variants",
                queryset=ProductVariant.objects.filter(is_active=True)
                .select_related("inventory")
                .prefetch_related(
                    Prefetch(
                        "attribute_values",
                        queryset=VariantAttributeValue.objects.select_related("attribute_value"),
                    )
                ),
            ),
        )
    )


def _parse_category_ids(request) -> list[str]:
    raw_values = []
    for param in ("category", "category_id", "category_ids"):
        val = request.query_params.get(param)
        if val:
            raw_values.extend([part.strip() for part in val.split(",") if part.strip()])
    return list(dict.fromkeys(raw_values))


def _apply_catalog_filters(queryset, request):
    category_ids = _parse_category_ids(request)
    if category_ids:
        queryset = queryset.filter(category_links__category_id__in=category_ids).distinct()

    search = (request.query_params.get("search") or request.query_params.get("q") or "").strip()
    if search:
        queryset = queryset.filter(
            Q(name__icontains=search)
            | Q(short_description__icontains=search)
            | Q(description__icontains=search)
            | Q(brand__icontains=search)
            | Q(sku__icontains=search)
            | Q(business__name__icontains=search)
        )

    ordering = (request.query_params.get("ordering") or "-published_at").strip()
    order_field = ALLOWED_ORDERING_FIELDS.get(ordering, "-published_at")
    return queryset.order_by(order_field)


class PublicCatalogProductListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        version = _catalog_version()
        query_sig = request.META.get("QUERY_STRING", "")
        cache_key = f"catalog:public:products:v{version}:{query_sig}"
        cached = cache.get(cache_key)
        if cached is not None:
            return Response(cached)

        queryset = _catalog_queryset().filter(
            publication_status=Product.PublicationStatus.PUBLISHED,
            visibility=Product.Visibility.PUBLIC,
            business__approval_status=Business.ApprovalStatus.APPROVED,
            business__publication_status=Business.PublicationStatus.PUBLISHED,
        )
        products = list(_apply_catalog_filters(queryset, request)[:100])
        data = CatalogProductSerializer(products, many=True).data
        cache.set(cache_key, data, timeout=60)
        return Response(data)


class PublicCatalogProductDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, product_id):
        version = _catalog_version()
        cache_key = f"catalog:public:product:{product_id}:v{version}"
        cached = cache.get(cache_key)
        if cached is not None:
            return Response(cached)

        product = get_object_or_404(
            _catalog_queryset(),
            pk=product_id,
            publication_status=Product.PublicationStatus.PUBLISHED,
            visibility=Product.Visibility.PUBLIC,
            business__approval_status=Business.ApprovalStatus.APPROVED,
            business__publication_status=Business.PublicationStatus.PUBLISHED,
        )
        data = CatalogProductSerializer(product).data
        cache.set(cache_key, data, timeout=60)
        return Response(data)


class PublicCatalogCategoryListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        version = _catalog_version()
        cache_key = f"catalog:public:categories:v{version}"
        cached = cache.get(cache_key)
        if cached is not None:
            return Response(cached)

        categories = Category.objects.filter(
            publication_status=Category.PublicationStatus.PUBLISHED,
            visibility=Category.Visibility.PUBLIC,
        ).filter(
            Q(business__isnull=True)
            | Q(
                business__approval_status=Business.ApprovalStatus.APPROVED,
                business__publication_status=Business.PublicationStatus.PUBLISHED,
            )
        ).values("id", "name", "slug", "parent_id", "sort_order")
        data = list(categories)
        cache.set(cache_key, data, timeout=60)
        return Response(data)


class PublicBusinessCatalogView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, business_id):
        business = get_object_or_404(
            Business,
            pk=business_id,
            approval_status=Business.ApprovalStatus.APPROVED,
            publication_status=Business.PublicationStatus.PUBLISHED,
        )
        queryset = _catalog_queryset().filter(
            business=business,
            publication_status=Product.PublicationStatus.PUBLISHED,
            visibility=Product.Visibility.PUBLIC,
        )
        products = list(_apply_catalog_filters(queryset, request)[:100])
        return Response(
            {
                "business": CatalogBusinessHeaderSerializer(business).data,
                "products": CatalogProductSerializer(products, many=True).data,
            }
        )