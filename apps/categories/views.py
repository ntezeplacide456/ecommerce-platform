
# from django.core.cache import cache
# from django.db.models import Q
# from django.shortcuts import get_object_or_404
# from rest_framework.permissions import AllowAny
# from rest_framework.response import Response
# from rest_framework.views import APIView

# from apps.businesses.models import Business
# from apps.categories.models import Category
# from apps.products.models import Product

# from .serializers import (
#     CatalogBusinessHeaderSerializer,
#     CatalogProductSerializer,
# )

# ALLOWED_ORDERING_FIELDS = {
#     "published_at": "published_at",
#     "-published_at": "-published_at",
#     "base_price": "base_price",
#     "-base_price": "-base_price",
#     "name": "name",
#     "-name": "-name",
#     "created_at": "created_at",
#     "-created_at": "-created_at",
# }


# def _parse_category_ids(request) -> list[str]:
#     raw_values = []
#     for param in ("category", "category_id", "category_ids"):
#         val = request.query_params.get(param)
#         if val:
#             raw_values.extend([part.strip() for part in val.split(",") if part.strip()])
#     return list(dict.fromkeys(raw_values))


# def _apply_catalog_filters(queryset, request):
#     category_ids = _parse_category_ids(request)
#     if category_ids:
#         queryset = queryset.filter(category_links__category_id__in=category_ids).distinct()

#     search = (request.query_params.get("search") or request.query_params.get("q") or "").strip()
#     if search:
#         queryset = queryset.filter(
#             Q(name__icontains=search)
#             | Q(short_description__icontains=search)
#             | Q(description__icontains=search)
#             | Q(brand__icontains=search)
#             | Q(sku__icontains=search)
#             | Q(business__name__icontains=search)
#         )

#     ordering = (request.query_params.get("ordering") or "-published_at").strip()
#     order_field = ALLOWED_ORDERING_FIELDS.get(ordering, "-published_at")
#     return queryset.order_by(order_field)


# class PublicCatalogProductListView(APIView):
#     permission_classes = [AllowAny]

#     def get(self, request):
#         query_sig = request.META.get("QUERY_STRING", "")
#         cache_key = f"catalog:public:products:v2:{query_sig}"
#         cached = cache.get(cache_key)
#         if cached is not None:
#             return Response(cached)

#         queryset = Product.objects.filter(
#             publication_status=Product.PublicationStatus.PUBLISHED,
#             visibility=Product.Visibility.PUBLIC,
#             business__approval_status=Business.ApprovalStatus.APPROVED,
#             business__publication_status=Business.PublicationStatus.PUBLISHED,
#         ).select_related("business")

#         products = _apply_catalog_filters(queryset, request)[:100]
#         data = CatalogProductSerializer(products, many=True).data
#         cache.set(cache_key, data, timeout=60)
#         return Response(data)


# class PublicCatalogProductDetailView(APIView):
#     permission_classes = [AllowAny]

#     def get(self, request, product_id):
#         cache_key = f"catalog:public:product:{product_id}:v2"
#         cached = cache.get(cache_key)
#         if cached is not None:
#             return Response(cached)

#         product = get_object_or_404(
#             Product.objects.select_related("business"),
#             pk=product_id,
#             publication_status=Product.PublicationStatus.PUBLISHED,
#             visibility=Product.Visibility.PUBLIC,
#             business__approval_status=Business.ApprovalStatus.APPROVED,
#             business__publication_status=Business.PublicationStatus.PUBLISHED,
#         )
#         data = CatalogProductSerializer(product).data
#         cache.set(cache_key, data, timeout=60)
#         return Response(data)


# class PublicCatalogCategoryListView(APIView):
#     permission_classes = [AllowAny]

#     def get(self, request):
#         cache_key = "catalog:public:categories:v1"
#         cached = cache.get(cache_key)
#         if cached is not None:
#             return Response(cached)

#         categories = Category.objects.filter(
#             publication_status=Category.PublicationStatus.PUBLISHED,
#             visibility=Category.Visibility.PUBLIC,
#             business__approval_status=Business.ApprovalStatus.APPROVED,
#             business__publication_status=Business.PublicationStatus.PUBLISHED,
#         ).values("id", "name", "slug", "parent_id", "sort_order")
#         data = list(categories)
#         cache.set(cache_key, data, timeout=60)
#         return Response(data)


# class PublicBusinessCatalogView(APIView):
#     permission_classes = [AllowAny]

#     def get(self, request, business_id):
#         business = get_object_or_404(
#             Business,
#             pk=business_id,
#             approval_status=Business.ApprovalStatus.APPROVED,
#             publication_status=Business.PublicationStatus.PUBLISHED,
#         )
#         queryset = Product.objects.filter(
#             business=business,
#             publication_status=Product.PublicationStatus.PUBLISHED,
#             visibility=Product.Visibility.PUBLIC,
#         ).select_related("business")

#         products = _apply_catalog_filters(queryset, request)[:100]
#         return Response(
#             {
#                 "business": CatalogBusinessHeaderSerializer(business).data,
#                 "products": CatalogProductSerializer(products, many=True).data,
#             }
#         )
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.text import slugify
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authorization.services import has_business_permission
from apps.businesses.models import Business

from .models import Category


def _serialize_category(category: Category) -> dict:
    return {
        "id": str(category.id),
        "business_id": str(category.business_id),
        "parent_id": str(category.parent_id) if category.parent_id else None,
        "name": category.name,
        "slug": category.slug,
        "description": category.description,
        "sort_order": category.sort_order,
        "publication_status": category.publication_status,
        "visibility": category.visibility,
        "published_at": category.published_at.isoformat() if category.published_at else None,
        "created_at": category.created_at.isoformat() if category.created_at else None,
        "updated_at": category.updated_at.isoformat() if category.updated_at else None,
    }


def _get_business_for_user(user, business_id, permission_code: str) -> Business:
    business = get_object_or_404(Business, pk=business_id)
    if not has_business_permission(user, business, permission_code):
        raise PermissionDenied("Not authorized for this business.")
    return business


class CategoryListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id):
        business = _get_business_for_user(request.user, business_id, "categories.view")
        categories = Category.objects.filter(business=business).order_by("sort_order", "name")
        return Response([_serialize_category(c) for c in categories])

    @transaction.atomic
    def post(self, request, business_id):
        business = _get_business_for_user(request.user, business_id, "categories.manage")
        name = (request.data.get("name") or "").strip()
        if not name:
            return Response({"name": ["This field is required."]}, status=status.HTTP_400_BAD_REQUEST)

        parent = None
        parent_id = request.data.get("parent_id") or request.data.get("parent")
        if parent_id:
            parent = get_object_or_404(Category, pk=parent_id, business=business)

        slug = (request.data.get("slug") or slugify(name) or "category")[:260]
        publication_status = request.data.get(
            "publication_status", Category.PublicationStatus.DRAFT
        )
        published_at = (
            timezone.now()
            if publication_status == Category.PublicationStatus.PUBLISHED
            else None
        )

        category = Category.objects.create(
            business=business,
            parent=parent,
            name=name,
            slug=slug,
            description=request.data.get("description", ""),
            sort_order=int(request.data.get("sort_order", 0) or 0),
            publication_status=publication_status,
            visibility=request.data.get("visibility", Category.Visibility.PUBLIC),
            published_at=published_at,
        )
        return Response(_serialize_category(category), status=status.HTTP_201_CREATED)


class CategoryTreeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id):
        business = _get_business_for_user(request.user, business_id, "categories.view")
        categories = list(
            Category.objects.filter(business=business).order_by("sort_order", "name")
        )
        nodes = {c.id: {**_serialize_category(c), "children": []} for c in categories}
        roots = []
        for cat in categories:
            node = nodes[cat.id]
            if cat.parent_id and cat.parent_id in nodes:
                nodes[cat.parent_id]["children"].append(node)
            else:
                roots.append(node)
        return Response(roots)


class CategoryDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id, category_id):
        business = _get_business_for_user(request.user, business_id, "categories.view")
        category = get_object_or_404(Category, pk=category_id, business=business)
        return Response(_serialize_category(category))

    @transaction.atomic
    def patch(self, request, business_id, category_id):
        business = _get_business_for_user(request.user, business_id, "categories.manage")
        category = get_object_or_404(Category, pk=category_id, business=business)

        if "name" in request.data and request.data["name"]:
            category.name = str(request.data["name"]).strip()
        if "slug" in request.data and request.data["slug"]:
            category.slug = str(request.data["slug"]).strip()[:260]
        if "description" in request.data:
            category.description = request.data["description"] or ""
        if "sort_order" in request.data:
            category.sort_order = int(request.data["sort_order"] or 0)
        if "visibility" in request.data:
            category.visibility = request.data["visibility"]
        if "parent_id" in request.data or "parent" in request.data:
            parent_id = request.data.get("parent_id", request.data.get("parent"))
            category.parent = (
                get_object_or_404(Category, pk=parent_id, business=business)
                if parent_id
                else None
            )
        if "publication_status" in request.data:
            category.publication_status = request.data["publication_status"]
            if (
                category.publication_status == Category.PublicationStatus.PUBLISHED
                and not category.published_at
            ):
                category.published_at = timezone.now()

        category.save()
        return Response(_serialize_category(category))

    def put(self, request, business_id, category_id):
        return self.patch(request, business_id, category_id)

    @transaction.atomic
    def delete(self, request, business_id, category_id):
        business = _get_business_for_user(request.user, business_id, "categories.manage")
        category = get_object_or_404(Category, pk=category_id, business=business)
        category.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)